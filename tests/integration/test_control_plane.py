from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
import threading
import unittest
import uuid
from pathlib import Path

from control_plane.authority import SignedRequest
from control_plane.service import ControlPlane
from control_plane.validation import SchemaRegistry


REPO = Path(__file__).resolve().parents[2]


class ControlPlaneIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.container = Path(self.temporary.name)
        self.root = self.container / "project"
        schema_target = self.root / "00_project_definition_and_architecture" / "schemas"
        model_target = (self.root / "00_project_definition_and_architecture" / "02_execution_contract"
                        / "sg3_state_task_artifact_dependency")
        schema_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(REPO / "00_project_definition_and_architecture" / "schemas", schema_target)
        model_target.mkdir(parents=True, exist_ok=True)
        shutil.copy2(
            REPO / "00_project_definition_and_architecture" / "02_execution_contract"
            / "sg3_state_task_artifact_dependency" / "task_state_model.yaml",
            model_target / "task_state_model.yaml")
        (self.root / ".gitignore").write_text(".control_plane/\n", encoding="utf-8")
        self.git("init")
        self.git("config", "user.name", "Control Plane Test")
        self.git("config", "user.email", "control-plane-test@local")
        self.git("add", ".")
        self.git("commit", "-m", "test fixture")
        self.control = ControlPlane(
            self.root, key_store_path=self.container / "private-keys")
        result = self.control.bootstrap()
        self.assertIn(result["status"], {"INITIALIZED", "ALREADY_INITIALIZED"})

    def tearDown(self):
        self.temporary.cleanup()

    def git(self, *arguments: str):
        return subprocess.run(
            ["git", "-C", str(self.root), *arguments], check=True,
            capture_output=True, text=True)

    @staticmethod
    def task_contract(task_id: str, status: str = "DRAFT") -> dict:
        return {
            "task_id": task_id, "title": f"Synthetic task {task_id}", "phase": "P0",
            "step_group": "SYN", "scientific_purpose": "Validate the control-plane lifecycle safely.",
            "depends_on": [], "consumes": [], "produces": [], "invalidates": [],
            "input_selector": {}, "preconditions": ["task_schema_valid"],
            "operation": {"type": "SYNTHETIC", "description": "No biological data"},
            "acceptance_criteria": ["Control behavior matches the declared contract"],
            "blocking_conditions": [], "allowed_flags": [], "risk_class": "GATE_CRITICAL",
            "executor_role": "EXECUTOR",
            "reviewer_role": ["TECHNICAL_STATISTICAL_REVIEWER"],
            "approval_role": ["RC_AUTHORITY"],
            "retry_policy": {"maximum_attempts": 1, "retryable_errors": []},
            "checkpoint_policy": {"enabled": False, "boundaries": []},
            "idempotency_key": f"{task_id}-v1", "resource_limits": {},
            "security_classification": "INTERNAL", "status": status,
            "artifact_version": "1.0.0",
        }

    def sign(self, actor: str, payload: dict, key: str | None = None,
             idempotency: str | None = None) -> SignedRequest:
        keys = {"service:codex": "codex-executor-ed25519-v1",
                "person:27fan": "user-27fan-ed25519-v1",
                "system:audit": "audit-system-ed25519-v1"}
        return self.control.sign_request(
            actor, key or keys[actor], idempotency or f"TEST-{uuid.uuid4()}", payload)

    def register_task(self, task_id: str, status: str = "DRAFT"):
        result = self.control.register_task(self.sign("service:codex", {
            "operation": "REGISTER_TASK", "task": self.task_contract(task_id, status)}))
        self.assertTrue(result.allowed, result.to_dict())
        return result

    def artifact_contract(self, artifact_id: str, artifact_type: str, path: Path,
                          producer: str, version: str = "1.0.0") -> dict:
        relative = path.relative_to(self.root).as_posix()
        checksum = hashlib.sha256(path.read_bytes()).hexdigest()
        return {
            "artifact_id": artifact_id, "artifact_type": artifact_type,
            "schema_version": "1.0.0", "producer_task": producer, "consumer_tasks": [],
            "path": relative, "format": path.suffix.lstrip(".") or "text", "schema_ref": None,
            "required_fields": [], "source_artifact_hashes": {}, "content_checksum": checksum,
            "provenance_record": {"producer_task": producer, "synthetic": True},
            "validation_procedure": {"type": "sha256_and_contract"},
            "retention_rule": "retain_all_gate_critical_versions",
            "sensitivity_classification": "INTERNAL", "version": version, "status": "DRAFT"}

    def register_valid_artifact(self, artifact_id: str, artifact_type: str,
                                producer: str, filename: str):
        path = self.root / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"artifact": artifact_id}) + "\n", encoding="utf-8")
        contract = self.artifact_contract(artifact_id, artifact_type, path, producer)
        registered = self.control.register_artifact(self.sign("service:codex", {
            "operation": "REGISTER_ARTIFACT", "artifact": contract}))
        self.assertTrue(registered.allowed, registered.to_dict())
        validated = self.control.validate_artifact(self.sign("system:audit", {
            "operation": "VALIDATE_ARTIFACT", "artifact_id": artifact_id, "version": "1.0.0"}))
        self.assertTrue(validated.allowed, validated.to_dict())
        return path

    def transition_event(self, event_id: str) -> dict:
        row = self.control.database.row(
            "SELECT payload_json FROM events WHERE event_id=?", (event_id,)
        )
        self.assertIsNotNone(row)
        payload = json.loads(row["payload_json"])
        return payload["outcome_payload"]["transition_event"]

    def test_missing_identity_is_rejected_and_audited(self):
        request = SignedRequest("", "", "MISSING-ID", {
            "operation": "RECORD_REVIEW", "subject_kind": "TASK", "subject_id": "NOPE",
            "event_type": "required_reviews_approved", "verdict": "APPROVED",
            "role_name": "TECHNICAL_STATISTICAL_REVIEWER"}, "")
        result = self.control.record_review(request)
        self.assertEqual(result.reason_code, "MISSING_ACTOR_ID")
        self.assertIsNotNone(result.event_id)

    def test_generated_allowed_and_rejected_transition_events_validate(self):
        registry = SchemaRegistry(
            self.root / "00_project_definition_and_architecture" / "schemas"
        )
        for suffix, actor, expected in (
            ("ALLOW", "service:codex", "ALLOWED"),
            ("REJECT", "system:audit", "REJECTED"),
        ):
            task_id = f"SYN-TASK-EVENT-{suffix}"
            self.register_task(task_id, "DRAFT")
            self.register_valid_artifact(
                f"SYN-ART-EVENT-{suffix}", "task_contract", task_id,
                f"synthetic/{suffix.lower()}-task-contract.json",
            )
            result = self.control.transition(self.sign(actor, {
                "operation": "TRANSITION_TASK",
                "task_id": task_id,
                "requested_state": "NOT_READY",
                "trigger": "TASK_CONTRACT_REGISTERED",
                "expected_state": "DRAFT",
                "expected_revision": 0,
            }))
            self.assertEqual(result.decision, expected, result.to_dict())
            document = self.transition_event(result.event_id)
            self.assertEqual(
                registry.validate("task_state_transition_event.schema.json", document),
                [],
            )

    def test_same_principal_cannot_review_own_task(self):
        self.register_task("SYN-TASK-SELF", "AWAITING_REVIEW")
        with self.control.database.transaction() as connection:
            connection.execute(
                "UPDATE tasks SET executor_actor_id='person:27fan' WHERE task_id='SYN-TASK-SELF'")
        result = self.control.record_review(self.sign("person:27fan", {
            "operation": "RECORD_REVIEW", "subject_kind": "TASK",
            "subject_id": "SYN-TASK-SELF", "subject_version": "1.0.0",
            "event_type": "required_reviews_approved", "verdict": "APPROVED",
            "role_name": "TECHNICAL_STATISTICAL_REVIEWER", "rationale": "Looks correct."}))
        self.assertEqual(result.reason_code, "SELF_APPROVAL_PROHIBITED")

    def test_idempotent_replay_and_conflict(self):
        payload = {"operation": "REGISTER_TASK", "task": self.task_contract("SYN-TASK-IDEMP")}
        request = self.sign("service:codex", payload, idempotency="SAME-KEY")
        first = self.control.register_task(request)
        second = self.control.register_task(request)
        self.assertEqual(first.to_dict(), second.to_dict())
        changed = self.sign("service:codex", {
            "operation": "REGISTER_TASK", "task": self.task_contract("SYN-TASK-OTHER")},
            idempotency="SAME-KEY")
        conflict = self.control.register_task(changed)
        self.assertEqual(conflict.reason_code, "IDEMPOTENCY_CONFLICT")

    def test_concurrent_transition_uses_expected_state_and_revision(self):
        self.register_task("SYN-TASK-RACE", "READY")
        self.register_valid_artifact("SYN-ART-CONTRACT", "task_contract", "SYN-TASK-RACE",
                                     "synthetic/task_contract.json")
        self.register_valid_artifact("SYN-ART-INPUT", "input_manifest", "SYN-TASK-RACE",
                                     "synthetic/input_manifest.json")
        results = []
        barrier = threading.Barrier(2)

        def run(index: int):
            barrier.wait()
            results.append(self.control.transition(self.sign("service:codex", {
                "operation": "TRANSITION_TASK", "task_id": "SYN-TASK-RACE",
                "requested_state": "RUNNING", "trigger": "EXECUTION_STARTED",
                "expected_state": "READY",
                "expected_revision": 0}, idempotency=f"RACE-{index}")))

        threads = [threading.Thread(target=run, args=(index,)) for index in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sum(result.allowed for result in results), 1)
        self.assertIn("CONCURRENT_STATE_MODIFICATION", {result.reason_code for result in results})

    def add_edge(self, edge_id: str, source_kind: str, source_id: str,
                 target_kind: str, target_id: str, edge_type: str,
                 materiality: str = "MATERIAL"):
        edge = {"edge_id": edge_id, "source_kind": source_kind, "source_id": source_id,
                "source_version": None, "target_kind": target_kind, "target_id": target_id,
                "target_version": None, "edge_type": edge_type, "materiality": materiality}
        return self.control.add_dependency(self.sign(
            "service:codex", {"operation": "ADD_DEPENDENCY", "edge": edge}))

    def test_targeted_invalidation_leaves_unrelated_branch_current(self):
        self.register_task("SYN-TASK-A", "PASSED")
        self.register_task("SYN-TASK-B", "PASSED")
        self.register_task("SYN-TASK-X", "PASSED")
        self.register_valid_artifact(
            "SYN-ART-UPSTREAM", "source_manifest", "SYN-TASK-A", "synthetic/upstream.json")
        edge = self.add_edge(
            "EDGE-UP-B", "ARTIFACT", "SYN-ART-UPSTREAM", "TASK", "SYN-TASK-B",
            "TASK_CONSUMES_ARTIFACT")
        self.assertTrue(edge.allowed, edge.to_dict())
        result = self.control.invalidate(self.sign("system:audit", {
            "operation": "INVALIDATE", "artifact_id": "SYN-ART-UPSTREAM",
            "cause": "Synthetic upstream correction"}))
        self.assertTrue(result.allowed, result.to_dict())
        states = {row["task_id"]: row["state"] for row in self.control.status()}
        self.assertEqual(states["SYN-TASK-B"], "STALE")
        self.assertEqual(states["SYN-TASK-X"], "PASSED")

    def test_cycle_creation_is_rejected(self):
        self.register_task("SYN-TASK-CYCLE-A")
        self.register_task("SYN-TASK-CYCLE-B")
        first = self.add_edge(
            "EDGE-A-B", "TASK", "SYN-TASK-CYCLE-A", "TASK", "SYN-TASK-CYCLE-B",
            "TASK_DEPENDS_ON_TASK")
        self.assertTrue(first.allowed, first.to_dict())
        second = self.add_edge(
            "EDGE-B-A", "TASK", "SYN-TASK-CYCLE-B", "TASK", "SYN-TASK-CYCLE-A",
            "TASK_DEPENDS_ON_TASK")
        self.assertEqual(second.reason_code, "CYCLE_DETECTED")

    def review_artifact(self, artifact_id: str, version: str):
        result = self.control.record_review(self.sign("person:27fan", {
            "operation": "RECORD_REVIEW", "subject_kind": "ARTIFACT",
            "subject_id": artifact_id, "subject_version": version,
            "event_type": "required_reviews_approved", "verdict": "APPROVED",
            "role_name": "TECHNICAL_STATISTICAL_REVIEWER",
            "rationale": "Independent synthetic technical review passed."}))
        self.assertTrue(result.allowed, result.to_dict())

    def lock_artifact(self, artifact_id: str, version: str):
        self.control.export_audit()
        result = self.control.lock_artifact(self.sign("person:27fan", {
            "operation": "LOCK_ARTIFACT", "artifact_id": artifact_id,
            "version": version, "rationale": "Synthetic lock approval."}))
        self.assertTrue(result.allowed, result.to_dict())
        return result

    def test_locked_artifact_tampering_is_detected(self):
        self.register_task("SYN-TASK-PRODUCER", "PASSED")
        with self.control.database.transaction() as connection:
            connection.execute(
                "UPDATE tasks SET executor_actor_id='service:codex' WHERE task_id='SYN-TASK-PRODUCER'")
        path = self.register_valid_artifact(
            "SYN-ART-LOCK", "result_manifest", "SYN-TASK-PRODUCER", "synthetic/lock.json")
        self.git("add", path.relative_to(self.root).as_posix())
        self.git("commit", "-m", "add lock fixture")
        self.review_artifact("SYN-ART-LOCK", "1.0.0")
        self.lock_artifact("SYN-ART-LOCK", "1.0.0")
        path.write_text('{"tampered":true}\n', encoding="utf-8")
        result = self.control.validate_artifact(self.sign("system:audit", {
            "operation": "VALIDATE_ARTIFACT", "artifact_id": "SYN-ART-LOCK",
            "version": "1.0.0"}))
        self.assertEqual(result.reason_code, "LOCKED_ARTIFACT_TAMPERED")

    def test_locked_replacement_supersedes_and_stales_descendant(self):
        self.register_task("SYN-TASK-SOURCE", "PASSED")
        self.register_task("SYN-TASK-DOWNSTREAM", "PASSED")
        with self.control.database.transaction() as connection:
            connection.execute(
                "UPDATE tasks SET executor_actor_id='service:codex' WHERE task_id='SYN-TASK-SOURCE'")
        old_path = self.register_valid_artifact(
            "SYN-ART-VERSIONED", "policy", "SYN-TASK-SOURCE", "synthetic/policy-v1.json")
        self.git("add", old_path.relative_to(self.root).as_posix())
        self.git("commit", "-m", "add policy v1")
        self.review_artifact("SYN-ART-VERSIONED", "1.0.0")
        self.lock_artifact("SYN-ART-VERSIONED", "1.0.0")
        new_path = self.root / "synthetic" / "policy-v2.json"
        new_path.write_text('{"version":2}\n', encoding="utf-8")
        revised = self.control.revise_artifact(self.sign("service:codex", {
            "operation": "REVISE_ARTIFACT", "artifact_id": "SYN-ART-VERSIONED",
            "from_version": "1.0.0", "new_version": "2.0.0",
            "new_path": new_path.relative_to(self.root).as_posix(), "reason": "Synthetic correction"}))
        self.assertTrue(revised.allowed, revised.to_dict())
        validated = self.control.validate_artifact(self.sign("system:audit", {
            "operation": "VALIDATE_ARTIFACT", "artifact_id": "SYN-ART-VERSIONED",
            "version": "2.0.0"}))
        self.assertTrue(validated.allowed, validated.to_dict())
        self.git("add", new_path.relative_to(self.root).as_posix())
        self.git("commit", "-m", "add policy v2")
        self.review_artifact("SYN-ART-VERSIONED", "2.0.0")
        self.lock_artifact("SYN-ART-VERSIONED", "2.0.0")
        edge = self.add_edge(
            "EDGE-POLICY-DOWNSTREAM", "ARTIFACT", "SYN-ART-VERSIONED", "TASK",
            "SYN-TASK-DOWNSTREAM", "TASK_CONSUMES_ARTIFACT")
        self.assertTrue(edge.allowed, edge.to_dict())
        self.control.export_audit()
        result = self.control.supersede_artifact(self.sign("person:27fan", {
            "operation": "SUPERSEDE_ARTIFACT", "artifact_id": "SYN-ART-VERSIONED",
            "old_version": "1.0.0", "new_version": "2.0.0",
            "rationale": "Replace the corrected policy version after independent review."}))
        self.assertTrue(result.allowed, result.to_dict())
        self.assertIn("TASK:SYN-TASK-DOWNSTREAM", result.affected_objects)
        artifacts = [row for row in self.control.artifacts()
                     if row["artifact_id"] == "SYN-ART-VERSIONED"]
        statuses = {row["version"]: row["status"] for row in artifacts}
        self.assertEqual(statuses, {"1.0.0": "SUPERSEDED", "2.0.0": "LOCKED"})

    def test_audit_export_verification_and_rebuild(self):
        self.register_task("SYN-TASK-AUDIT")
        manifest = self.control.export_audit()
        self.assertGreater(manifest["last_event_sequence"], 0)
        verification = self.control.verify_audit()
        self.assertEqual(verification["validation_status"], "PASS", verification)
        snapshot = (self.root / "00_project_definition_and_architecture" / "manifests"
                    / "control_plane" / "control_plane_snapshot.json")
        target = self.container / "rebuilt.sqlite3"
        rebuilt = self.control.rebuild_database(snapshot, target)
        self.assertEqual(rebuilt["status"], "REBUILT")
        self.assertTrue(target.is_file())


if __name__ == "__main__":
    unittest.main()
