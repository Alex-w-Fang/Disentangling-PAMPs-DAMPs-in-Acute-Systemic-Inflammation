"""Artifact registry, dependency graph, validation, locking, and supersession."""

from __future__ import annotations

import json
import subprocess
import uuid
from collections import deque
from pathlib import Path
from typing import Any

from .authority import AuthorityManager, IdentityContext, SignedRequest
from .database import ControlPlaneDB
from .errors import Decision, canonical_json, sha256_file, utcnow
from .validation import SchemaRegistry, load_document


class ArtifactOperations:
    def __init__(self, database: ControlPlaneDB, authority: AuthorityManager,
                 schemas: SchemaRegistry, project_root: str | Path):
        self.database = database
        self.authority = authority
        self.schemas = schemas
        self.project_root = Path(project_root).resolve()

    def _path(self, relative_path: str) -> Path:
        path = (self.project_root / relative_path).resolve()
        try:
            path.relative_to(self.project_root)
        except ValueError as exc:
            raise ValueError("Artifact path escapes the project root") from exc
        return path

    def _verified(self, connection: Any, request: SignedRequest, event_type: str,
                  object_kind: str, object_id: str | None
                  ) -> tuple[IdentityContext | None, Decision | None]:
        replay = self.authority.check_idempotency(connection, request)
        if replay is not None:
            if replay.reason_code == "IDEMPOTENCY_CONFLICT":
                replay = self.authority.append_without_idempotency(
                    connection, request, replay, event_type=event_type,
                    object_kind=object_kind, object_id=object_id)
            return None, replay
        verified = self.authority.verify(connection, request)
        if isinstance(verified, Decision):
            return None, self.authority.append_outcome(
                connection, request, verified, event_type=event_type,
                object_kind=object_kind, object_id=object_id)
        return verified, None

    def register_artifact(self, request: SignedRequest) -> Decision:
        artifact = dict(request.payload.get("artifact", {}))
        artifact_id, version = artifact.get("artifact_id"), artifact.get("version")
        with self.database.transaction() as connection:
            identity, response = self._verified(
                connection, request, "ARTIFACT_REGISTERED", "ARTIFACT", artifact_id)
            if response is not None:
                return response
            assert identity is not None
            if not identity.roles.intersection({"EXECUTOR", "SYSTEM_ORCHESTRATOR"}):
                decision = Decision.rejected("UNAUTHORIZED_ROLE", "Executor authority required")
                return self.authority.append_outcome(
                    connection, request, decision, event_type="ARTIFACT_REGISTERED",
                    object_kind="ARTIFACT", object_id=artifact_id)
            errors = self.schemas.validate("artifact.schema.json", artifact)
            if errors:
                decision = Decision.rejected(
                    "ARTIFACT_SCHEMA_INVALID", "Artifact record is invalid",
                    details={"errors": errors})
                return self.authority.append_outcome(
                    connection, request, decision, event_type="ARTIFACT_REGISTERED",
                    object_kind="ARTIFACT", object_id=artifact_id)
            path = self._path(artifact["path"])
            if not path.is_file():
                decision = Decision.rejected("ARTIFACT_FILE_MISSING", "Artifact file is absent")
                return self.authority.append_outcome(
                    connection, request, decision, event_type="ARTIFACT_REGISTERED",
                    object_kind="ARTIFACT", object_id=artifact_id)
            actual_checksum = sha256_file(str(path))
            if actual_checksum.lower() != artifact["content_checksum"].lower():
                decision = Decision.rejected(
                    "CHECKSUM_MISMATCH", "Declared checksum differs from artifact bytes",
                    details={"actual_checksum": actual_checksum})
                return self.authority.append_outcome(
                    connection, request, decision, event_type="ARTIFACT_REGISTERED",
                    object_kind="ARTIFACT", object_id=artifact_id)
            if connection.execute(
                "SELECT 1 FROM artifact_versions WHERE artifact_id=? AND version=?",
                (artifact_id, version)).fetchone():
                decision = Decision.rejected("ARTIFACT_VERSION_EXISTS", "Version already exists")
                return self.authority.append_outcome(
                    connection, request, decision, event_type="ARTIFACT_REGISTERED",
                    object_kind="ARTIFACT", object_id=artifact_id)
            if artifact.get("producer_task") and not connection.execute(
                "SELECT 1 FROM tasks WHERE task_id=?", (artifact["producer_task"],)).fetchone():
                decision = Decision.rejected("UNKNOWN_PRODUCER_TASK", "Producer task is absent")
                return self.authority.append_outcome(
                    connection, request, decision, event_type="ARTIFACT_REGISTERED",
                    object_kind="ARTIFACT", object_id=artifact_id)
            now = utcnow()
            connection.execute(
                "INSERT OR IGNORE INTO artifacts(artifact_id,artifact_type,current_version,created_at) VALUES(?,?,NULL,?)",
                (artifact_id, artifact["artifact_type"], now))
            connection.execute(
                """INSERT INTO artifact_versions(
                    artifact_id,version,path,checksum,status,producer_task,schema_ref,
                    source_hashes_json,provenance_json,validation_json,retention_rule,
                    sensitivity_classification,git_commit,revision,created_at,updated_at
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,NULL,0,?,?)""",
                (artifact_id, version, artifact["path"], actual_checksum, artifact["status"],
                 artifact.get("producer_task"), artifact.get("schema_ref"),
                 canonical_json(artifact["source_artifact_hashes"]),
                 canonical_json(artifact["provenance_record"]),
                 canonical_json({"valid": False, "registered_only": True}),
                 artifact["retention_rule"], artifact["sensitivity_classification"], now, now))
            decision = Decision.allowed_result(
                "Artifact version registered", object_id=artifact_id, revision=0)
            return self.authority.append_outcome(
                connection, request, decision, event_type="ARTIFACT_REGISTERED",
                object_kind="ARTIFACT", object_id=artifact_id,
                payload={**request.payload, "actual_checksum": actual_checksum})

    def _validate_version(self, connection: Any, row: Any) -> tuple[bool, dict[str, Any]]:
        path = self._path(row["path"])
        result: dict[str, Any] = {
            "path_exists": path.is_file(), "checksum_matches": False,
            "schema_valid": True, "source_hashes_current": True,
            "provenance_complete": bool(json.loads(row["provenance_json"])), "errors": []}
        if not path.is_file():
            result["errors"].append("ARTIFACT_FILE_MISSING")
            return False, result
        actual = sha256_file(str(path))
        result["actual_checksum"] = actual
        result["checksum_matches"] = actual.lower() == row["checksum"].lower()
        if not result["checksum_matches"]:
            result["errors"].append("CHECKSUM_MISMATCH")
        if row["schema_ref"]:
            try:
                schema_errors = self.schemas.validate(row["schema_ref"], load_document(path))
            except Exception as exc:
                schema_errors = [{"path": "$", "message": str(exc)}]
            result["schema_valid"] = not schema_errors
            if schema_errors:
                result["errors"].append("CONTENT_SCHEMA_INVALID")
                result["schema_errors"] = schema_errors
        for source_id, expected_hash in json.loads(row["source_hashes_json"]).items():
            source = connection.execute(
                """SELECT av.checksum,av.status FROM artifacts a JOIN artifact_versions av
                   ON av.artifact_id=a.artifact_id AND av.version=a.current_version
                   WHERE a.artifact_id=?""", (source_id,)).fetchone()
            if (source is None or source["checksum"].lower() != expected_hash.lower()
                    or source["status"] in {"STALE", "SUPERSEDED", "REJECTED"}):
                result["source_hashes_current"] = False
                result["errors"].append(f"STALE_SOURCE:{source_id}")
        result["valid"] = all(result[key] for key in (
            "path_exists", "checksum_matches", "schema_valid",
            "source_hashes_current", "provenance_complete"))
        return bool(result["valid"]), result

    def validate_artifact(self, request: SignedRequest) -> Decision:
        artifact_id, version = request.payload.get("artifact_id"), request.payload.get("version")
        with self.database.transaction() as connection:
            identity, response = self._verified(
                connection, request, "ARTIFACT_VALIDATED", "ARTIFACT", artifact_id)
            if response is not None:
                return response
            assert identity is not None
            if not identity.roles.intersection({"AUTOMATED_VALIDATOR", "TECHNICAL_STATISTICAL_REVIEWER"}):
                decision = Decision.rejected("UNAUTHORIZED_ROLE", "Validator authority required")
                return self.authority.append_outcome(
                    connection, request, decision, event_type="ARTIFACT_VALIDATED",
                    object_kind="ARTIFACT", object_id=artifact_id)
            row = connection.execute(
                "SELECT * FROM artifact_versions WHERE artifact_id=? AND version=?",
                (artifact_id, version)).fetchone()
            if row is None:
                decision = Decision.rejected("UNKNOWN_ARTIFACT_VERSION", "Version is absent")
            elif row["status"] in {"LOCKED", "SUPERSEDED"}:
                valid, validation = self._validate_version(connection, row)
                decision = (Decision.allowed_result("Locked artifact remains valid") if valid else
                            Decision.rejected("LOCKED_ARTIFACT_TAMPERED",
                                              "Locked artifact no longer matches", details=validation))
            else:
                valid, validation = self._validate_version(connection, row)
                connection.execute(
                    """UPDATE artifact_versions SET status=?,validation_json=?,revision=revision+1,updated_at=?
                       WHERE artifact_id=? AND version=?""",
                    ("VALIDATED" if valid else "REJECTED", canonical_json(validation),
                     utcnow(), artifact_id, version))
                decision = (Decision.allowed_result(
                    "Artifact bytes, schema, provenance, and sources validate",
                    object_id=artifact_id, revision=row["revision"] + 1, details=validation)
                    if valid else Decision.rejected(
                        "ARTIFACT_VALIDATION_FAILED", "Artifact validation failed",
                        object_id=artifact_id, details=validation))
            return self.authority.append_outcome(
                connection, request, decision, event_type="ARTIFACT_VALIDATED",
                object_kind="ARTIFACT", object_id=artifact_id)

    def revise_artifact(self, request: SignedRequest) -> Decision:
        artifact_id = request.payload.get("artifact_id")
        old_version = request.payload.get("from_version")
        new_version, new_path = request.payload.get("new_version"), request.payload.get("new_path")
        with self.database.transaction() as connection:
            identity, response = self._verified(
                connection, request, "ARTIFACT_REVISION_OPENED", "ARTIFACT", artifact_id)
            if response is not None:
                return response
            assert identity is not None
            source = connection.execute(
                "SELECT * FROM artifact_versions WHERE artifact_id=? AND version=?",
                (artifact_id, old_version)).fetchone()
            destination = self._path(new_path)
            if "EXECUTOR" not in identity.roles:
                decision = Decision.rejected("UNAUTHORIZED_ROLE", "Executor authority required")
            elif source is None:
                decision = Decision.rejected("UNKNOWN_ARTIFACT_VERSION", "Source version is absent")
            elif connection.execute(
                "SELECT 1 FROM artifact_versions WHERE artifact_id=? AND version=?",
                (artifact_id, new_version)).fetchone():
                decision = Decision.rejected("ARTIFACT_VERSION_EXISTS", "Replacement version exists")
            elif not destination.is_file():
                decision = Decision.rejected(
                    "ARTIFACT_FILE_MISSING", "Create the replacement file before registration")
            else:
                now = utcnow()
                connection.execute(
                    """INSERT INTO artifact_versions(
                        artifact_id,version,path,checksum,status,producer_task,schema_ref,
                        source_hashes_json,provenance_json,validation_json,retention_rule,
                        sensitivity_classification,git_commit,revision,created_at,updated_at
                    ) VALUES(?,?,?,?, 'DRAFT',?,?,?,?,?,?,?,NULL,0,?,?)""",
                    (artifact_id, new_version, new_path, sha256_file(str(destination)),
                     source["producer_task"], source["schema_ref"], source["source_hashes_json"],
                     source["provenance_json"], canonical_json({"valid": False, "revision_opened": True}),
                     source["retention_rule"], source["sensitivity_classification"], now, now))
                decision = Decision.allowed_result(
                    "Replacement draft registered; predecessor remains authoritative",
                    object_id=artifact_id, revision=0)
            return self.authority.append_outcome(
                connection, request, decision, event_type="ARTIFACT_REVISION_OPENED",
                object_kind="ARTIFACT", object_id=artifact_id)

    @staticmethod
    def _node_exists(connection: Any, kind: str, object_id: str) -> bool:
        table, column = (("tasks", "task_id") if kind == "TASK"
                         else ("artifacts", "artifact_id"))
        return bool(connection.execute(
            f"SELECT 1 FROM {table} WHERE {column}=?", (object_id,)).fetchone())

    @staticmethod
    def _would_cycle(connection: Any, source_kind: str, source_id: str,
                     target_kind: str, target_id: str) -> bool:
        source = (source_kind, source_id)
        queue, seen = deque([(target_kind, target_id)]), set()
        while queue:
            node = queue.popleft()
            if node == source:
                return True
            if node in seen:
                continue
            seen.add(node)
            for row in connection.execute(
                """SELECT target_kind,target_id FROM dependency_edges
                   WHERE source_kind=? AND source_id=? AND active=1""", node).fetchall():
                queue.append((row["target_kind"], row["target_id"]))
        return False

    def add_dependency(self, request: SignedRequest) -> Decision:
        edge, edge_id = dict(request.payload.get("edge", {})), request.payload.get("edge", {}).get("edge_id")
        with self.database.transaction() as connection:
            identity, response = self._verified(
                connection, request, "DEPENDENCY_EDGE_ADDED", "EDGE", edge_id)
            if response is not None:
                return response
            assert identity is not None
            if not identity.roles.intersection({"EXECUTOR", "SYSTEM_ORCHESTRATOR"}):
                decision = Decision.rejected("UNAUTHORIZED_ROLE", "Executor authority required")
            else:
                errors = self.schemas.validate("dependency_edge.schema.json", edge)
                if errors:
                    decision = Decision.rejected(
                        "DEPENDENCY_SCHEMA_INVALID", "Dependency edge is invalid",
                        details={"errors": errors})
                elif not self._node_exists(connection, edge["source_kind"], edge["source_id"]):
                    decision = Decision.rejected("UNKNOWN_DEPENDENCY_SOURCE", "Source is absent")
                elif not self._node_exists(connection, edge["target_kind"], edge["target_id"]):
                    decision = Decision.rejected("UNKNOWN_DEPENDENCY_TARGET", "Target is absent")
                elif self._would_cycle(connection, edge["source_kind"], edge["source_id"],
                                       edge["target_kind"], edge["target_id"]):
                    decision = Decision.rejected("CYCLE_DETECTED", "Edge would create a cycle")
                else:
                    connection.execute(
                        """INSERT INTO dependency_edges(
                            edge_id,source_kind,source_id,source_version,target_kind,target_id,
                            target_version,edge_type,materiality,active,created_at
                        ) VALUES(?,?,?,?,?,?,?,?,?,1,?)""",
                        (edge_id, edge["source_kind"], edge["source_id"], edge.get("source_version"),
                         edge["target_kind"], edge["target_id"], edge.get("target_version"),
                         edge["edge_type"], edge["materiality"], utcnow()))
                    decision = Decision.allowed_result("Dependency edge registered", object_id=edge_id)
            return self.authority.append_outcome(
                connection, request, decision, event_type="DEPENDENCY_EDGE_ADDED",
                object_kind="EDGE", object_id=edge_id)

    def _git_record(self, relative_path: str) -> tuple[str | None, str | None]:
        safe = f"safe.directory={self.project_root.as_posix()}"
        status = subprocess.run(
            ["git", "-c", safe, "-C", str(self.project_root), "status", "--porcelain", "--", relative_path],
            capture_output=True, text=True, check=False)
        if status.returncode != 0:
            return None, "GIT_REPOSITORY_UNAVAILABLE"
        if status.stdout.strip():
            return None, "ARTIFACT_NOT_COMMITTED"
        commit = subprocess.run(
            ["git", "-c", safe, "-C", str(self.project_root), "log", "-1", "--format=%H", "--", relative_path],
            capture_output=True, text=True, check=False)
        value = commit.stdout.strip()
        return ((value, None) if commit.returncode == 0 and value
                else (None, "ARTIFACT_NOT_COMMITTED"))

    def lock_artifact(self, request: SignedRequest) -> Decision:
        artifact_id, version = request.payload.get("artifact_id"), request.payload.get("version")
        with self.database.transaction() as connection:
            identity, response = self._verified(
                connection, request, "ARTIFACT_LOCKED", "ARTIFACT", artifact_id)
            if response is not None:
                return response
            assert identity is not None
            row = connection.execute(
                "SELECT * FROM artifact_versions WHERE artifact_id=? AND version=?",
                (artifact_id, version)).fetchone()
            export_state = connection.execute(
                "SELECT status FROM export_state WHERE singleton=1").fetchone()["status"]
            if export_state != "CURRENT":
                decision = Decision.rejected(
                    "AUDIT_EXPORT_PENDING", "Export and verify the audit chain before locking")
            elif "RC_AUTHORITY" not in identity.roles:
                decision = Decision.rejected("UNAUTHORIZED_ROLE", "Only RC authority may lock")
            elif row is None:
                decision = Decision.rejected("UNKNOWN_ARTIFACT_VERSION", "Version is absent")
            elif row["status"] != "VALIDATED":
                decision = Decision.rejected("ARTIFACT_NOT_VALIDATED", "Validated status is required")
            else:
                valid, validation = self._validate_version(connection, row)
                producer = (connection.execute(
                    "SELECT executor_actor_id FROM tasks WHERE task_id=?", (row["producer_task"],)).fetchone()
                    if row["producer_task"] else None)
                executor_principal = None
                if producer and producer["executor_actor_id"]:
                    actor = connection.execute(
                        "SELECT principal_id FROM actors WHERE actor_id=?",
                        (producer["executor_actor_id"],)).fetchone()
                    executor_principal = actor["principal_id"] if actor else None
                reviews = connection.execute(
                    """SELECT principal_id,role_name,verdict FROM reviews
                       WHERE subject_kind='ARTIFACT' AND subject_id=? AND subject_version=?""",
                    (artifact_id, version)).fetchall()
                independent = [review for review in reviews
                    if review["verdict"] in {"APPROVED", "APPROVED_WITH_FLAGS"}
                    and review["principal_id"] != executor_principal
                    and review["role_name"] in {"TECHNICAL_STATISTICAL_REVIEWER",
                        "GOVERNANCE_SECURITY_REVIEWER", "SCIENTIFIC_REVIEWER"}]
                commit, git_error = self._git_record(row["path"])
                if executor_principal and executor_principal == identity.principal_id:
                    decision = Decision.rejected(
                        "SELF_APPROVAL_PROHIBITED", "Producer principal cannot lock its work")
                elif not valid:
                    decision = Decision.rejected(
                        "ARTIFACT_VALIDATION_FAILED", "Lock-time validation failed", details=validation)
                elif not independent:
                    decision = Decision.rejected(
                        "MISSING_REQUIRED_REVIEW", "Independent signed review is required")
                elif git_error:
                    decision = Decision.rejected(git_error, "Artifact must be committed before lock")
                else:
                    decision = Decision.allowed_result("Artifact version locked", object_id=artifact_id)
                    final = self.authority.append_outcome(
                        connection, request, decision, event_type="ARTIFACT_LOCKED",
                        object_kind="ARTIFACT", object_id=artifact_id,
                        payload={**request.payload, "checksum": row["checksum"], "git_commit": commit})
                    connection.execute(
                        """UPDATE artifact_versions SET status='LOCKED',git_commit=?,
                                  revision=revision+1,updated_at=?
                           WHERE artifact_id=? AND version=?""",
                        (commit, utcnow(), artifact_id, version))
                    connection.execute("UPDATE artifacts SET current_version=? WHERE artifact_id=?",
                                       (version, artifact_id))
                    connection.execute(
                        """INSERT INTO locks(
                            lock_id,artifact_id,version,checksum,git_commit,actor_id,
                            principal_id,key_id,event_id,locked_at
                        ) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                        (f"LOCK-{uuid.uuid4()}", artifact_id, version, row["checksum"], commit,
                         identity.actor_id, identity.principal_id, identity.key_id,
                         final.event_id, utcnow()))
                    return final
            return self.authority.append_outcome(
                connection, request, decision, event_type="ARTIFACT_LOCKED",
                object_kind="ARTIFACT", object_id=artifact_id)

    @staticmethod
    def _propagate_staleness(connection: Any, artifact_id: str) -> list[str]:
        affected: list[str] = []
        queue, seen = deque([("ARTIFACT", artifact_id)]), set()
        while queue:
            kind, object_id = queue.popleft()
            if (kind, object_id) in seen:
                continue
            seen.add((kind, object_id))
            edges = connection.execute(
                """SELECT target_kind,target_id,materiality FROM dependency_edges
                   WHERE source_kind=? AND source_id=? AND active=1""",
                (kind, object_id)).fetchall()
            for edge in edges:
                if edge["materiality"] == "NONMATERIAL":
                    continue
                target_kind, target_id = edge["target_kind"], edge["target_id"]
                if target_kind == "TASK":
                    row = connection.execute(
                        "SELECT state FROM tasks WHERE task_id=?", (target_id,)).fetchone()
                    if row:
                        new_state = ("STALE" if row["state"] in {"PASSED", "PASSED_WITH_FLAGS"}
                                     else "NOT_READY")
                        if row["state"] not in {"SUPERSEDED", "CANCELLED", "FAILED", new_state}:
                            connection.execute(
                                "UPDATE tasks SET state=?,revision=revision+1,updated_at=? WHERE task_id=?",
                                (new_state, utcnow(), target_id))
                            affected.append(f"TASK:{target_id}")
                        for produced in connection.execute(
                            "SELECT DISTINCT artifact_id FROM artifact_versions WHERE producer_task=?",
                            (target_id,)).fetchall():
                            queue.append(("ARTIFACT", produced["artifact_id"]))
                else:
                    cursor = connection.execute(
                        """UPDATE artifact_versions SET status='STALE',revision=revision+1,updated_at=?
                           WHERE artifact_id=? AND status IN ('VALIDATED','LOCKED')""",
                        (utcnow(), target_id))
                    if cursor.rowcount:
                        affected.append(f"ARTIFACT:{target_id}")
                    queue.append(("ARTIFACT", target_id))
        return sorted(set(affected))

    def supersede_artifact(self, request: SignedRequest) -> Decision:
        artifact_id = request.payload.get("artifact_id")
        old_version = request.payload.get("old_version")
        new_version = request.payload.get("new_version")
        with self.database.transaction() as connection:
            identity, response = self._verified(
                connection, request, "ARTIFACT_SUPERSEDED", "ARTIFACT", artifact_id)
            if response is not None:
                return response
            assert identity is not None
            old = connection.execute(
                "SELECT * FROM artifact_versions WHERE artifact_id=? AND version=?",
                (artifact_id, old_version)).fetchone()
            new = connection.execute(
                "SELECT * FROM artifact_versions WHERE artifact_id=? AND version=?",
                (artifact_id, new_version)).fetchone()
            export_state = connection.execute(
                "SELECT status FROM export_state WHERE singleton=1").fetchone()["status"]
            if export_state != "CURRENT":
                decision = Decision.rejected(
                    "AUDIT_EXPORT_PENDING", "Export and verify the audit chain before supersession")
            elif "RC_AUTHORITY" not in identity.roles:
                decision = Decision.rejected("UNAUTHORIZED_ROLE", "Only RC authority may supersede")
            elif old is None or new is None:
                decision = Decision.rejected("UNKNOWN_ARTIFACT_VERSION", "Old or new version is absent")
            elif old["status"] != "LOCKED" or new["status"] != "LOCKED":
                decision = Decision.rejected(
                    "REPLACEMENT_NOT_LOCKED", "Both predecessor and replacement must be locked")
            else:
                connection.execute(
                    """UPDATE artifact_versions SET status='SUPERSEDED',revision=revision+1,updated_at=?
                       WHERE artifact_id=? AND version=?""", (utcnow(), artifact_id, old_version))
                connection.execute("UPDATE artifacts SET current_version=? WHERE artifact_id=?",
                                   (new_version, artifact_id))
                affected = self._propagate_staleness(connection, artifact_id)
                decision = Decision.allowed_result(
                    "Replacement made authoritative and descendants invalidated",
                    object_id=artifact_id, affected_objects=tuple(affected))
                final = self.authority.append_outcome(
                    connection, request, decision, event_type="ARTIFACT_SUPERSEDED",
                    object_kind="ARTIFACT", object_id=artifact_id,
                    payload={**request.payload, "affected_objects": affected})
                connection.execute(
                    """INSERT INTO supersessions(
                        supersession_id,artifact_id,old_version,new_version,rationale,
                        actor_id,principal_id,key_id,event_id,created_at
                    ) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                    (f"SUPER-{uuid.uuid4()}", artifact_id, old_version, new_version,
                     request.payload["rationale"], identity.actor_id, identity.principal_id,
                     identity.key_id, final.event_id, utcnow()))
                return final
            return self.authority.append_outcome(
                connection, request, decision, event_type="ARTIFACT_SUPERSEDED",
                object_kind="ARTIFACT", object_id=artifact_id)

    def invalidate(self, request: SignedRequest) -> Decision:
        artifact_id = request.payload.get("artifact_id")
        with self.database.transaction() as connection:
            identity, response = self._verified(
                connection, request, "DEPENDENCY_INVALIDATION", "ARTIFACT", artifact_id)
            if response is not None:
                return response
            assert identity is not None
            if not identity.roles.intersection({"SYSTEM_ORCHESTRATOR", "RC_AUTHORITY"}):
                decision = Decision.rejected(
                    "UNAUTHORIZED_ROLE", "Invalidation requires orchestrator or RC authority")
            elif not connection.execute(
                "SELECT 1 FROM artifacts WHERE artifact_id=?", (artifact_id,)).fetchone():
                decision = Decision.rejected("UNKNOWN_ARTIFACT", "Source artifact is absent")
            else:
                affected = self._propagate_staleness(connection, artifact_id)
                decision = Decision.allowed_result(
                    "Targeted staleness propagation completed", object_id=artifact_id,
                    affected_objects=tuple(affected))
            return self.authority.append_outcome(
                connection, request, decision, event_type="DEPENDENCY_INVALIDATION",
                object_kind="ARTIFACT", object_id=artifact_id,
                payload={**request.payload, "affected_objects": list(decision.affected_objects)})

    def graph(self) -> list[dict[str, Any]]:
        return [dict(row) for row in self.database.rows(
            "SELECT * FROM dependency_edges WHERE active=1 ORDER BY edge_id")]

    def artifacts(self) -> list[dict[str, Any]]:
        return [dict(row) for row in self.database.rows(
            """SELECT a.artifact_id,a.artifact_type,a.current_version,av.version,
                      av.path,av.checksum,av.status,av.producer_task,av.git_commit,av.revision
               FROM artifacts a JOIN artifact_versions av ON av.artifact_id=a.artifact_id
               ORDER BY a.artifact_id,av.version""")]
