"""Registry-backed task registration, facts, reviews, and state transitions."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any, Mapping

from .authority import AuthorityManager, IdentityContext, SignedRequest
from .database import ControlPlaneDB
from .errors import Decision, canonical_json, utcnow
from .task_state_machine import TaskStateMachine, TransitionContext
from .validation import SchemaRegistry


EXECUTOR_FACTS = {
    "blocker_recorded",
    "blocker_recoverable",
    "blocker_resolved",
    "cancellation_reason_recorded",
    "checkpoint_recorded",
    "correction_complete",
    "corrective_action_defined",
    "execution_complete",
    "failure_classified_retryable",
    "failure_classified_nonrecoverable",
    "partial_outputs_disposed",
    "partial_outputs_quarantined",
    "replacement_output_versioned",
}
VALIDATOR_FACTS = {
    "affected_dependency_changed",
    "affected_scope_identified",
    "automated_validation_passed",
    "blocking_failure_confirmed",
    "checksums_present",
    "defect_remediable",
    "dependency_impact_assessed",
    "impact_assessed",
    "inputs_current",
    "no_blocking_findings",
    "output_schemas_valid",
    "provenance_complete",
    "readiness_revalidated",
}
AUTHORITY_FACTS = {
    "allowed_flags_declared",
    "all_required_reviews_complete",
    "change_request_approved",
    "correction_scope_defined",
    "downstream_flag_propagation_defined",
    "flags_accepted",
    "replacement_artifact_locked",
    "replacement_authorized",
    "replacement_registered",
    "rerun_authorized",
    "retry_limit_available",
    "retry_policy_authorizes",
    "review_disposition_recorded",
}


class TaskOperations:
    def __init__(
        self,
        database: ControlPlaneDB,
        authority: AuthorityManager,
        schemas: SchemaRegistry,
        machine: TaskStateMachine,
        project_root: str | Path,
    ):
        self.database = database
        self.authority = authority
        self.schemas = schemas
        self.machine = machine
        self.project_root = Path(project_root).resolve()

    @staticmethod
    def _has_role(identity: IdentityContext, allowed: set[str]) -> bool:
        return bool(identity.roles.intersection(allowed))

    def _verified(
        self,
        connection: Any,
        request: SignedRequest,
        event_type: str,
        object_kind: str,
        object_id: str | None,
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
                connection,
                request,
                verified,
                event_type=event_type,
                object_kind=object_kind,
                object_id=object_id,
            )
        return verified, None

    def register_task(self, request: SignedRequest) -> Decision:
        contract = dict(request.payload.get("task", {}))
        task_id = contract.get("task_id")
        with self.database.transaction() as connection:
            identity, response = self._verified(
                connection, request, "TASK_REGISTRATION", "TASK", task_id
            )
            if response is not None:
                return response
            assert identity is not None
            if not self._has_role(identity, {"EXECUTOR", "SYSTEM_ORCHESTRATOR"}):
                decision = Decision.rejected(
                    "UNAUTHORIZED_ROLE", "Only an executor or orchestrator may register tasks"
                )
                return self.authority.append_outcome(
                    connection,
                    request,
                    decision,
                    event_type="TASK_REGISTRATION",
                    object_kind="TASK",
                    object_id=task_id,
                )
            errors = self.schemas.validate("task.schema.json", contract)
            if errors:
                decision = Decision.rejected(
                    "TASK_SCHEMA_INVALID",
                    "Task contract does not satisfy task.schema.json",
                    object_id=task_id,
                    details={"errors": errors},
                )
                return self.authority.append_outcome(
                    connection,
                    request,
                    decision,
                    event_type="TASK_REGISTRATION",
                    object_kind="TASK",
                    object_id=task_id,
                )
            if connection.execute(
                "SELECT 1 FROM tasks WHERE task_id=?", (task_id,)
            ).fetchone():
                decision = Decision.rejected(
                    "TASK_ALREADY_EXISTS", "Task IDs are immutable and may not be reused"
                )
                return self.authority.append_outcome(
                    connection,
                    request,
                    decision,
                    event_type="TASK_REGISTRATION",
                    object_kind="TASK",
                    object_id=task_id,
                )
            now = utcnow()
            connection.execute(
                """INSERT INTO tasks(
                    task_id,title,risk_class,state,revision,contract_json,
                    executor_actor_id,attempt_id,created_at,updated_at
                ) VALUES(?,?,?,?,0,?,NULL,NULL,?,?)""",
                (
                    task_id,
                    contract["title"],
                    contract["risk_class"],
                    contract["status"],
                    canonical_json(contract),
                    now,
                    now,
                ),
            )
            decision = Decision.allowed_result(
                "Task contract registered", object_id=task_id, revision=0
            )
            return self.authority.append_outcome(
                connection,
                request,
                decision,
                event_type="TASK_REGISTRATION",
                object_kind="TASK",
                object_id=task_id,
            )

    def record_fact(self, request: SignedRequest) -> Decision:
        task_id = request.payload.get("task_id")
        fact_name = request.payload.get("fact_name")
        value = bool(request.payload.get("value"))
        with self.database.transaction() as connection:
            identity, response = self._verified(
                connection, request, "TASK_FACT_RECORDED", "TASK", task_id
            )
            if response is not None:
                return response
            assert identity is not None
            if fact_name in EXECUTOR_FACTS:
                allowed = {"EXECUTOR"}
            elif fact_name in VALIDATOR_FACTS:
                allowed = {"AUTOMATED_VALIDATOR", "SYSTEM_ORCHESTRATOR"}
            elif fact_name in AUTHORITY_FACTS:
                allowed = {
                    "SCIENTIFIC_REVIEWER",
                    "TECHNICAL_STATISTICAL_REVIEWER",
                    "GOVERNANCE_SECURITY_REVIEWER",
                    "RC_AUTHORITY",
                }
            else:
                allowed = {"SYSTEM_ORCHESTRATOR"}
            if not self._has_role(identity, allowed):
                decision = Decision.rejected(
                    "FACT_AUTHORITY_REQUIRED",
                    "The acting role may not assert this condition",
                    object_id=task_id,
                    details={"fact_name": fact_name, "allowed_roles": sorted(allowed)},
                )
                return self.authority.append_outcome(
                    connection,
                    request,
                    decision,
                    event_type="TASK_FACT_RECORDED",
                    object_kind="TASK",
                    object_id=task_id,
                )
            if not connection.execute(
                "SELECT 1 FROM tasks WHERE task_id=?", (task_id,)
            ).fetchone():
                decision = Decision.rejected("UNKNOWN_TASK", "Task is not registered")
                return self.authority.append_outcome(
                    connection,
                    request,
                    decision,
                    event_type="TASK_FACT_RECORDED",
                    object_kind="TASK",
                    object_id=task_id,
                )
            decision = Decision.allowed_result(
                "Authoritative task fact recorded", object_id=task_id
            )
            final = self.authority.append_outcome(
                connection,
                request,
                decision,
                event_type="TASK_FACT_RECORDED",
                object_kind="TASK",
                object_id=task_id,
            )
            connection.execute(
                """INSERT OR REPLACE INTO task_facts(
                    task_id,fact_name,value,source_event_id,actor_id,recorded_at
                ) VALUES(?,?,?,?,?,?)""",
                (task_id, fact_name, int(value), final.event_id, identity.actor_id, utcnow()),
            )
            return final

    def record_review(self, request: SignedRequest) -> Decision:
        subject_kind = request.payload.get("subject_kind")
        subject_id = request.payload.get("subject_id")
        subject_version = request.payload.get("subject_version")
        event_type = request.payload.get("event_type")
        verdict = request.payload.get("verdict")
        role_name = request.payload.get("role_name")
        with self.database.transaction() as connection:
            identity, response = self._verified(
                connection, request, "SIGNED_REVIEW_RECORDED", subject_kind, subject_id
            )
            if response is not None:
                return response
            assert identity is not None
            if role_name not in identity.roles or role_name not in {
                "AUTOMATED_VALIDATOR",
                "SCIENTIFIC_REVIEWER",
                "TECHNICAL_STATISTICAL_REVIEWER",
                "GOVERNANCE_SECURITY_REVIEWER",
                "RC_AUTHORITY",
            }:
                decision = Decision.rejected(
                    "UNAUTHORIZED_ROLE", "The signature does not hold the declared review role"
                )
                return self.authority.append_outcome(
                    connection,
                    request,
                    decision,
                    event_type="SIGNED_REVIEW_RECORDED",
                    object_kind=subject_kind,
                    object_id=subject_id,
                )
            if subject_kind == "TASK":
                task = connection.execute(
                    "SELECT executor_actor_id FROM tasks WHERE task_id=?", (subject_id,)
                ).fetchone()
                if task is None:
                    decision = Decision.rejected("UNKNOWN_TASK", "Task is not registered")
                    return self.authority.append_outcome(
                        connection,
                        request,
                        decision,
                        event_type="SIGNED_REVIEW_RECORDED",
                        object_kind=subject_kind,
                        object_id=subject_id,
                    )
                if task["executor_actor_id"]:
                    executor = connection.execute(
                        "SELECT principal_id FROM actors WHERE actor_id=?",
                        (task["executor_actor_id"],),
                    ).fetchone()
                    if executor and executor["principal_id"] == identity.principal_id:
                        decision = Decision.rejected(
                            "SELF_APPROVAL_PROHIBITED",
                            "The executor principal cannot review or approve its own task",
                        )
                        return self.authority.append_outcome(
                            connection,
                            request,
                            decision,
                            event_type="SIGNED_REVIEW_RECORDED",
                            object_kind=subject_kind,
                            object_id=subject_id,
                        )
            review_id = f"REV-{uuid.uuid4()}"
            connection.execute(
                """INSERT INTO reviews(
                    review_id,subject_kind,subject_id,subject_version,event_type,verdict,
                    actor_id,principal_id,role_name,key_id,payload_json,request_signature,created_at
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    review_id,
                    subject_kind,
                    subject_id,
                    subject_version,
                    event_type,
                    verdict,
                    identity.actor_id,
                    identity.principal_id,
                    role_name,
                    identity.key_id,
                    canonical_json(request.payload),
                    request.signature,
                    utcnow(),
                ),
            )
            decision = Decision.allowed_result(
                "Signed independent review recorded",
                object_id=subject_id,
                details={"review_id": review_id},
            )
            return self.authority.append_outcome(
                connection,
                request,
                decision,
                event_type="SIGNED_REVIEW_RECORDED",
                object_kind=subject_kind,
                object_id=subject_id,
            )

    def _dependency_states(self, connection: Any, task_id: str) -> dict[str, str]:
        states: dict[str, str] = {}
        edges = connection.execute(
            """SELECT * FROM dependency_edges
               WHERE target_kind='TASK' AND target_id=? AND active=1""",
            (task_id,),
        ).fetchall()
        for edge in edges:
            if edge["source_kind"] == "TASK":
                row = connection.execute(
                    "SELECT state FROM tasks WHERE task_id=?", (edge["source_id"],)
                ).fetchone()
                states[f"TASK:{edge['source_id']}"] = row["state"] if row else "MISSING"
            else:
                if edge["source_version"]:
                    row = connection.execute(
                        """SELECT status FROM artifact_versions
                           WHERE artifact_id=? AND version=?""",
                        (edge["source_id"], edge["source_version"]),
                    ).fetchone()
                else:
                    row = connection.execute(
                        """SELECT av.status FROM artifacts a JOIN artifact_versions av
                           ON av.artifact_id=a.artifact_id AND av.version=a.current_version
                           WHERE a.artifact_id=?""",
                        (edge["source_id"],),
                    ).fetchone()
                status = row["status"] if row else "MISSING"
                states[f"ARTIFACT:{edge['source_id']}"] = {
                    "LOCKED": "PASSED",
                    "VALIDATED": "PASSED",
                }.get(status, status)
        return states

    def _derived_context(
        self,
        connection: Any,
        task: Any,
        identity: IdentityContext,
        request: SignedRequest,
    ) -> TransitionContext:
        task_id = task["task_id"]
        contract = json.loads(task["contract_json"])
        facts = {
            row["fact_name"]
            for row in connection.execute(
                "SELECT fact_name FROM task_facts WHERE task_id=? AND value=1", (task_id,)
            ).fetchall()
            if not row["fact_name"].startswith("blocker:")
        }
        if not self.schemas.validate("task.schema.json", contract):
            facts.update({"task_schema_valid", "task_contract_complete"})
        facts.update({"authorization_valid", "idempotency_key_present"})
        dependency_states = self._dependency_states(connection, task_id)
        if all(value in {"PASSED", "PASSED_WITH_FLAGS"} for value in dependency_states.values()):
            facts.add("dependencies_satisfied")
        artifact_rows = connection.execute(
            """SELECT av.*,a.artifact_type FROM artifact_versions av
               JOIN artifacts a ON a.artifact_id=av.artifact_id
               WHERE av.producer_task=? AND av.status IN ('VALIDATED','LOCKED')""",
            (task_id,),
        ).fetchall()
        artifact_types = {row["artifact_type"] for row in artifact_rows}
        if artifact_rows or not contract.get("produces"):
            facts.add("inputs_available")
            if all(row["checksum"] for row in artifact_rows):
                facts.add("checksums_present")
            if all(json.loads(row["provenance_json"]) for row in artifact_rows):
                facts.add("provenance_complete")
            if all(json.loads(row["validation_json"]).get("valid") for row in artifact_rows):
                facts.add("output_schemas_valid")
        reviews = connection.execute(
            """SELECT event_type,verdict,role_name FROM reviews
               WHERE subject_kind='TASK' AND subject_id=?""",
            (task_id,),
        ).fetchall()
        review_events = {
            row["event_type"]
            for row in reviews
            if row["verdict"] in {"APPROVED", "APPROVED_WITH_FLAGS"}
        }
        if "automated_validation_passed" in review_events:
            facts.add("automated_validation_passed")
        required_roles = set(contract.get("reviewer_role", [])) | set(
            contract.get("approval_role", [])
        )
        approved_roles = {
            row["role_name"]
            for row in reviews
            if row["verdict"] in {"APPROVED", "APPROVED_WITH_FLAGS"}
        }
        if required_roles and required_roles.issubset(approved_roles):
            facts.add("all_required_reviews_complete")
        if not any(row["verdict"] in {"CORRECTION_REQUIRED", "REJECTED"} for row in reviews):
            facts.add("no_blocking_findings")
        blockers = frozenset(
            row["fact_name"].split(":", 1)[1]
            for row in connection.execute(
                "SELECT fact_name FROM task_facts WHERE task_id=? AND value=1", (task_id,)
            ).fetchall()
            if row["fact_name"].startswith("blocker:")
        )
        executor_principal = None
        if task["executor_actor_id"]:
            row = connection.execute(
                "SELECT principal_id FROM actors WHERE actor_id=?",
                (task["executor_actor_id"],),
            ).fetchone()
            executor_principal = row["principal_id"] if row else None
        return TransitionContext(
            task_id=task_id,
            current_state=task["state"],
            requested_state=request.payload["requested_state"],
            trigger=request.payload["trigger"],
            actor_id=identity.actor_id,
            actor_principal_id=identity.principal_id,
            actor_roles=identity.roles,
            facts=frozenset(facts),
            artifact_types=frozenset(artifact_types),
            review_events=frozenset(review_events),
            dependency_states=dependency_states,
            invalidation_evidence=frozenset(),
            blockers=blockers,
            executor_actor_id=task["executor_actor_id"],
            executor_principal_id=executor_principal,
            event_context={
                "event_id": request.idempotency_key,
                "attempt_id": task["attempt_id"] or f"ATTEMPT-{uuid.uuid4()}",
                "task_version": contract["artifact_version"],
                "input_artifact_versions": contract.get("consumes", []),
            },
        )

    def _transition_event_document(
        self,
        context: TransitionContext,
        identity: IdentityContext,
        request: SignedRequest,
        decision: Decision,
    ) -> dict[str, Any]:
        transition = next(
            (
                item
                for item in self.machine.transitions
                if item["transition_id"] == decision.transition_id
            ),
            None,
        )
        eligible_roles = (
            sorted(identity.roles.intersection(transition["allowed_roles"]))
            if transition
            else sorted(identity.roles)
        )
        represented_roles = eligible_roles or sorted(identity.roles)
        asserted_role = represented_roles[0] if represented_roles else "SYSTEM_ORCHESTRATOR"
        return {
            "event_id": context.event_context["event_id"],
            "task_id": context.task_id,
            "transition_id": decision.transition_id,
            "from_state": context.current_state,
            "to_state": context.requested_state,
            "trigger": context.trigger,
            "actor": {
                "id": identity.actor_id,
                "asserted_role": asserted_role,
                "principal_id": identity.principal_id,
                "key_id": identity.key_id,
                "roles": sorted(identity.roles),
                "signature": request.signature,
            },
            "executor_id": context.executor_actor_id,
            "executor_principal_id": context.executor_principal_id,
            "task_version": context.event_context["task_version"],
            "attempt_id": context.event_context["attempt_id"],
            "input_artifact_versions": context.event_context["input_artifact_versions"],
            "decision": decision.decision,
            "reason_code": decision.reason_code,
            "idempotency_key": request.idempotency_key,
            "request_hash": request.request_hash,
            "recorded_at": utcnow(),
        }

    def transition(self, request: SignedRequest) -> Decision:
        task_id = request.payload.get("task_id")
        with self.database.transaction() as connection:
            identity, response = self._verified(
                connection, request, "TASK_TRANSITION", "TASK", task_id
            )
            if response is not None:
                return response
            assert identity is not None
            context: TransitionContext | None = None
            task = connection.execute(
                "SELECT * FROM tasks WHERE task_id=?", (task_id,)
            ).fetchone()
            if task is None:
                decision = Decision.rejected("UNKNOWN_TASK", "Task is not registered")
            elif (request.payload.get("expected_state") != task["state"]
                    or request.payload.get("expected_revision") != task["revision"]):
                decision = Decision.rejected(
                    "CONCURRENT_STATE_MODIFICATION",
                    "The authoritative state or revision changed after the caller read it",
                    object_id=task_id,
                    revision=task["revision"],
                )
            else:
                context = self._derived_context(connection, task, identity, request)
                decision = self.machine.evaluate(context)
                if (decision.allowed
                        and request.payload["requested_state"] in {"PASSED", "PASSED_WITH_FLAGS"}
                        and connection.execute(
                            "SELECT status FROM export_state WHERE singleton=1").fetchone()["status"]
                        != "CURRENT"):
                    decision = Decision.rejected(
                        "AUDIT_EXPORT_PENDING",
                        "Export and verify the audit chain before gate-critical passage",
                        object_id=task_id,
                        transition_id=decision.transition_id,
                    )
            if not decision.allowed:
                event_payload = (
                    {"transition_event": self._transition_event_document(
                        context, identity, request, decision)}
                    if context is not None else None
                )
                return self.authority.append_outcome(
                    connection,
                    request,
                    decision,
                    event_type="TASK_TRANSITION",
                    object_kind="TASK",
                    object_id=task_id,
                    payload=event_payload,
                )
            new_revision = task["revision"] + 1
            executor_actor_id = task["executor_actor_id"]
            attempt_id = task["attempt_id"]
            if request.payload["requested_state"] == "RUNNING":
                executor_actor_id = identity.actor_id
                attempt_id = context.event_context["attempt_id"]
            connection.execute(
                """UPDATE tasks SET state=?,revision=?,executor_actor_id=?,
                          attempt_id=?,updated_at=? WHERE task_id=? AND revision=?""",
                (
                    request.payload["requested_state"],
                    new_revision,
                    executor_actor_id,
                    attempt_id,
                    utcnow(),
                    task_id,
                    task["revision"],
                ),
            )
            if connection.total_changes == 0:
                decision = Decision.rejected(
                    "CONCURRENT_STATE_MODIFICATION", "Concurrent state update was detected"
                )
            else:
                decision = Decision.allowed_result(
                    "Task state changed atomically",
                    object_id=task_id,
                    revision=new_revision,
                    transition_id=decision.transition_id,
                )
            return self.authority.append_outcome(
                connection,
                request,
                decision,
                event_type="TASK_TRANSITION",
                object_kind="TASK",
                object_id=task_id,
                payload={**request.payload, "derived_context": {
                    "facts": sorted(context.facts),
                    "artifact_types": sorted(context.artifact_types),
                    "review_events": sorted(context.review_events),
                    "dependency_states": dict(context.dependency_states),
                    "invalidation_evidence": sorted(context.invalidation_evidence),
                }, "transition_event": self._transition_event_document(
                    context, identity, request, decision)},
            )

    def status(self, task_id: str | None = None) -> list[dict[str, Any]]:
        sql = "SELECT task_id,title,risk_class,state,revision,executor_actor_id,updated_at FROM tasks"
        params: tuple[Any, ...] = ()
        if task_id:
            sql += " WHERE task_id=?"
            params = (task_id,)
        sql += " ORDER BY task_id"
        return [dict(row) for row in self.database.rows(sql, params)]

    def ready(self) -> list[dict[str, Any]]:
        return self.status_rows("READY")

    def status_rows(self, state: str) -> list[dict[str, Any]]:
        return [
            dict(row)
            for row in self.database.rows(
                """SELECT task_id,title,risk_class,state,revision,updated_at
                   FROM tasks WHERE state=? ORDER BY task_id""",
                (state,),
            )
        ]

    def explain_block(self, task_id: str) -> dict[str, Any]:
        connection = self.database.connect()
        try:
            task = connection.execute(
                "SELECT * FROM tasks WHERE task_id=?", (task_id,)
            ).fetchone()
            if task is None:
                return {"task_id": task_id, "reason_code": "UNKNOWN_TASK"}
            dependencies = self._dependency_states(connection, task_id)
            false_facts = [
                row["fact_name"]
                for row in connection.execute(
                    "SELECT fact_name FROM task_facts WHERE task_id=? AND value=0",
                    (task_id,),
                ).fetchall()
            ]
            return {
                "task_id": task_id,
                "state": task["state"],
                "revision": task["revision"],
                "blocking_dependencies": {
                    key: value
                    for key, value in dependencies.items()
                    if value not in {"PASSED", "PASSED_WITH_FLAGS"}
                },
                "false_facts": sorted(false_facts),
            }
        finally:
            connection.close()
