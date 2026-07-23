"""Signed request verification, role lookup, bootstrap identities, and auditing."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from .database import ControlPlaneDB
from .errors import Decision, canonical_json, sha256_text, utcnow
from .signing import KeyDescriptor, KeyStore, verify_payload


ROLE_DESCRIPTIONS = {
    "EXECUTOR": "Runs declared task operations without approval authority.",
    "AUTOMATED_VALIDATOR": "Records reproducible automated validation evidence.",
    "SCIENTIFIC_REVIEWER": "Reviews scientific meaning and claim boundaries.",
    "TECHNICAL_STATISTICAL_REVIEWER": "Reviews implementation and statistical validity.",
    "GOVERNANCE_SECURITY_REVIEWER": "Reviews governance, access, and security controls.",
    "RC_AUTHORITY": "Issues formal release-candidate and lock authorization.",
    "SYSTEM_ORCHESTRATOR": "Performs policy-governed automatic lifecycle actions.",
}


@dataclass(frozen=True)
class SignedRequest:
    actor_id: str
    key_id: str
    idempotency_key: str
    payload: Mapping[str, Any]
    signature: str

    @property
    def signed_content(self) -> dict[str, Any]:
        return {
            "actor_id": self.actor_id,
            "key_id": self.key_id,
            "idempotency_key": self.idempotency_key,
            "payload": dict(self.payload),
        }

    @property
    def request_hash(self) -> str:
        return sha256_text(canonical_json(self.signed_content))


@dataclass(frozen=True)
class IdentityContext:
    actor_id: str
    principal_id: str
    key_id: str
    roles: frozenset[str]


class AuthorityManager:
    def __init__(self, database: ControlPlaneDB, key_store: KeyStore):
        self.database = database
        self.key_store = key_store
        self._audit_key_id: str | None = None

    def _ensure_key(self, actor_id: str, key_id: str) -> KeyDescriptor:
        path = self.key_store.root / f"{key_id}.json"
        if path.exists():
            descriptor = self.key_store.descriptor(key_id)
            if descriptor.actor_id != actor_id:
                raise ValueError(f"Key {key_id} belongs to another actor")
            return descriptor
        return self.key_store.generate(actor_id, key_id)

    def bootstrap(self) -> dict[str, Any]:
        self.database.initialize()
        descriptors = {
            "person:27fan": self._ensure_key("person:27fan", "user-27fan-ed25519-v1"),
            "service:codex": self._ensure_key(
                "service:codex", "codex-executor-ed25519-v1"
            ),
            "system:audit": self._ensure_key("system:audit", "audit-system-ed25519-v1"),
        }
        now = utcnow()
        with self.database.transaction() as connection:
            existing = connection.execute(
                "SELECT value FROM metadata WHERE key='bootstrap_complete'"
            ).fetchone()
            if existing and existing["value"] == "true":
                return {
                    "status": "ALREADY_INITIALIZED",
                    "database": str(self.database.path),
                    "actors": sorted(descriptors),
                }
            actor_rows = [
                ("person:27fan", "person:27fan", "27fan", "PERSON"),
                ("service:codex", "service:codex", "Codex executor", "SERVICE"),
                ("system:audit", "system:audit", "Control-plane audit system", "SYSTEM"),
            ]
            connection.executemany(
                """INSERT OR REPLACE INTO actors(
                    actor_id,principal_id,display_name,actor_type,status,created_at
                ) VALUES(?,?,?,?, 'ACTIVE',?)""",
                [(*row, now) for row in actor_rows],
            )
            connection.executemany(
                "INSERT OR IGNORE INTO roles(role_name,description) VALUES(?,?)",
                list(ROLE_DESCRIPTIONS.items()),
            )
            for actor_id, descriptor in descriptors.items():
                connection.execute(
                    """INSERT OR REPLACE INTO identity_keys(
                        key_id,actor_id,algorithm,public_key,status,created_at,revoked_at
                    ) VALUES(?,?,?,?, 'ACTIVE',?,NULL)""",
                    (
                        descriptor.key_id,
                        actor_id,
                        descriptor.algorithm,
                        descriptor.public_key,
                        descriptor.created_at,
                    ),
                )
            assignments = {
                "person:27fan": {
                    "SCIENTIFIC_REVIEWER",
                    "TECHNICAL_STATISTICAL_REVIEWER",
                    "GOVERNANCE_SECURITY_REVIEWER",
                    "RC_AUTHORITY",
                },
                "service:codex": {"EXECUTOR"},
                "system:audit": {"AUTOMATED_VALIDATOR", "SYSTEM_ORCHESTRATOR"},
            }
            for actor_id, roles in assignments.items():
                for role in roles:
                    connection.execute(
                        """INSERT OR REPLACE INTO role_assignments(
                            actor_id,role_name,assigned_by,assigned_at,expires_at,status
                        ) VALUES(?,?, 'BOOTSTRAP',?,NULL,'ACTIVE')""",
                        (actor_id, role, now),
                    )
            connection.execute(
                "INSERT OR REPLACE INTO metadata(key,value) VALUES('audit_key_id',?)",
                (descriptors["system:audit"].key_id,),
            )
            self._audit_key_id = descriptors["system:audit"].key_id
            connection.execute(
                "INSERT OR REPLACE INTO metadata(key,value) VALUES('bootstrap_complete','true')"
            )
            event_id, _ = self.database.append_event(
                connection,
                event_type="CONTROL_PLANE_BOOTSTRAPPED",
                decision="ALLOWED",
                reason_code="OK",
                actor_id="system:audit",
                key_id=descriptors["system:audit"].key_id,
                object_kind="WAVE",
                object_id="WAVE_A",
                idempotency_key=None,
                request_hash=sha256_text("BOOTSTRAP_V1"),
                payload={
                    "actors": sorted(descriptors),
                    "roles": sorted(ROLE_DESCRIPTIONS),
                    "private_keys_in_repository": False,
                },
                request_signature=None,
                audit_key_id=descriptors["system:audit"].key_id,
                audit_signer=self.audit_signer,
            )
        return {
            "status": "INITIALIZED",
            "database": str(self.database.path),
            "event_id": event_id,
            "actors": sorted(descriptors),
        }

    def audit_key_id(self, connection: Any | None = None) -> str:
        if self._audit_key_id:
            return self._audit_key_id
        if connection is not None:
            row = connection.execute(
                "SELECT value FROM metadata WHERE key='audit_key_id'"
            ).fetchone()
        else:
            row = self.database.row(
                "SELECT value FROM metadata WHERE key='audit_key_id'"
            )
        if row is None:
            raise RuntimeError("Control plane is not bootstrapped")
        self._audit_key_id = row["value"]
        return self._audit_key_id

    def audit_signer(self, payload: Any) -> str:
        return self.key_store.sign(self.audit_key_id(), payload)

    def sign_request(
        self,
        actor_id: str,
        key_id: str,
        idempotency_key: str,
        payload: Mapping[str, Any],
    ) -> SignedRequest:
        unsigned = SignedRequest(actor_id, key_id, idempotency_key, payload, "")
        signature = self.key_store.sign(key_id, unsigned.signed_content)
        return SignedRequest(actor_id, key_id, idempotency_key, payload, signature)

    def verify(self, connection: Any, request: SignedRequest) -> IdentityContext | Decision:
        if not request.actor_id:
            return Decision.rejected(
                "MISSING_ACTOR_ID", "A nonempty actor_id is mandatory"
            )
        if not request.key_id:
            return Decision.rejected(
                "UNVERIFIED_ACTOR_IDENTITY", "A registered signing key is mandatory"
            )
        if not request.idempotency_key:
            return Decision.rejected(
                "MISSING_IDEMPOTENCY_KEY", "A nonempty idempotency key is mandatory"
            )
        if not request.signature:
            return Decision.rejected(
                "UNVERIFIED_ACTOR_IDENTITY", "The request is unsigned"
            )
        row = connection.execute(
            """SELECT a.actor_id,a.principal_id,a.status AS actor_status,
                      k.key_id,k.public_key,k.status AS key_status
               FROM actors a JOIN identity_keys k ON k.actor_id=a.actor_id
               WHERE a.actor_id=? AND k.key_id=?""",
            (request.actor_id, request.key_id),
        ).fetchone()
        if row is None:
            return Decision.rejected(
                "UNVERIFIED_ACTOR_IDENTITY", "Actor or key is not registered"
            )
        if row["actor_status"] != "ACTIVE" or row["key_status"] != "ACTIVE":
            return Decision.rejected(
                "UNVERIFIED_ACTOR_IDENTITY", "Actor or key is not active"
            )
        if not verify_payload(row["public_key"], request.signed_content, request.signature):
            return Decision.rejected(
                "UNVERIFIED_ACTOR_IDENTITY", "Signature verification failed"
            )
        roles = frozenset(
            item["role_name"]
            for item in connection.execute(
                """SELECT role_name FROM role_assignments
                   WHERE actor_id=? AND status='ACTIVE'
                     AND (expires_at IS NULL OR expires_at > ?)""",
                (request.actor_id, utcnow()),
            ).fetchall()
        )
        return IdentityContext(
            actor_id=row["actor_id"],
            principal_id=row["principal_id"],
            key_id=row["key_id"],
            roles=roles,
        )

    def check_idempotency(
        self, connection: Any, request: SignedRequest
    ) -> Decision | None:
        row = connection.execute(
            """SELECT request_hash,response_json FROM idempotency_records
               WHERE actor_id=? AND idempotency_key=?""",
            (request.actor_id, request.idempotency_key),
        ).fetchone()
        if row is None:
            return None
        if row["request_hash"] != request.request_hash:
            return Decision.rejected(
                "IDEMPOTENCY_CONFLICT",
                "The idempotency key was already used for different content",
            )
        data = json.loads(row["response_json"])
        if isinstance(data.get("affected_objects"), list):
            data["affected_objects"] = tuple(data["affected_objects"])
        return Decision(**data)

    @staticmethod
    def store_idempotency(
        connection: Any, request: SignedRequest, decision: Decision
    ) -> None:
        connection.execute(
            """INSERT INTO idempotency_records(
                actor_id,idempotency_key,request_hash,response_json,created_at
            ) VALUES(?,?,?,?,?)""",
            (
                request.actor_id,
                request.idempotency_key,
                request.request_hash,
                canonical_json(decision.to_dict()),
                utcnow(),
            ),
        )

    def append_outcome(
        self,
        connection: Any,
        request: SignedRequest,
        decision: Decision,
        *,
        event_type: str,
        object_kind: str | None,
        object_id: str | None,
        payload: Mapping[str, Any] | None = None,
    ) -> Decision:
        event_id, _ = self.database.append_event(
            connection,
            event_type=event_type,
            decision=decision.decision,
            reason_code=decision.reason_code,
            actor_id=request.actor_id or None,
            key_id=request.key_id or None,
            object_kind=object_kind,
            object_id=object_id,
            idempotency_key=request.idempotency_key,
            request_hash=request.request_hash,
            payload={
                "request_payload": dict(request.payload),
                "outcome_payload": dict(payload or {}),
            },
            request_signature=request.signature or None,
            audit_key_id=self.audit_key_id(connection),
            audit_signer=self.audit_signer,
        )
        final = Decision(
            decision=decision.decision,
            reason_code=decision.reason_code,
            message=decision.message,
            event_id=event_id,
            object_id=decision.object_id or object_id,
            revision=decision.revision,
            transition_id=decision.transition_id,
            affected_objects=decision.affected_objects,
            details=decision.details,
        )
        self.store_idempotency(connection, request, final)
        return final

    def append_without_idempotency(
        self,
        connection: Any,
        request: SignedRequest,
        decision: Decision,
        *,
        event_type: str,
        object_kind: str | None,
        object_id: str | None,
    ) -> Decision:
        """Audit an idempotency conflict without overwriting the original response."""
        event_id, _ = self.database.append_event(
            connection,
            event_type=event_type,
            decision=decision.decision,
            reason_code=decision.reason_code,
            actor_id=request.actor_id or None,
            key_id=request.key_id or None,
            object_kind=object_kind,
            object_id=object_id,
            idempotency_key=request.idempotency_key,
            request_hash=request.request_hash,
            payload={"request_payload": dict(request.payload), "outcome_payload": {}},
            request_signature=request.signature or None,
            audit_key_id=self.audit_key_id(connection),
            audit_signer=self.audit_signer,
        )
        return Decision(
            decision=decision.decision,
            reason_code=decision.reason_code,
            message=decision.message,
            event_id=event_id,
            object_id=decision.object_id or object_id,
            revision=decision.revision,
            transition_id=decision.transition_id,
            affected_objects=decision.affected_objects,
            details=decision.details,
        )
