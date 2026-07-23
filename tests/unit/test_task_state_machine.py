from __future__ import annotations

import json
import unittest
from pathlib import Path

from control_plane.task_state_machine import TaskStateMachine, TransitionContext


ROOT = Path(__file__).resolve().parents[2]
MODEL = (ROOT / "00_project_definition_and_architecture" / "02_execution_contract"
         / "sg3_state_task_artifact_dependency" / "task_state_model.yaml")


class TaskStateMachineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads(MODEL.read_text(encoding="utf-8"))
        cls.machine = TaskStateMachine(cls.model)

    @staticmethod
    def context(transition, **overrides):
        dependency_states = {"TASK:UPSTREAM": "PASSED"}
        if (transition["to_state"] == "STALE"
                and transition["trigger"] == "DEPENDENCY_INVALIDATED"):
            dependency_states = {"TASK:UPSTREAM": "STALE"}
        values = {
            "task_id": "SYN-TASK-001",
            "current_state": transition["from_state"],
            "requested_state": transition["to_state"],
            "trigger": transition["trigger"],
            "actor_id": "reviewer-1",
            "actor_principal_id": "principal-reviewer",
            "actor_roles": frozenset([transition["allowed_roles"][0]]),
            "facts": frozenset(transition["required_conditions"]),
            "artifact_types": frozenset(transition["required_artifacts"]),
            "review_events": frozenset(transition["required_review_events"]),
            "dependency_states": dependency_states,
            "invalidation_evidence": frozenset(),
            "executor_actor_id": "executor-1",
            "executor_principal_id": "principal-executor",
            "event_context": {"event_id": "E1", "attempt_id": "A1",
                              "task_version": "1.0.0", "input_artifact_versions": []},
        }
        values.update(overrides)
        return TransitionContext(**values)

    def test_all_declared_transitions_are_legal_with_authoritative_context(self):
        for transition in self.model["transitions"]:
            with self.subTest(transition=transition["transition_id"]):
                result = self.machine.evaluate(self.context(transition))
                self.assertTrue(result.allowed, result.to_dict())

    def test_missing_identity_fails_closed(self):
        transition = next(x for x in self.model["transitions"] if x["transition_id"] == "T017")
        result = self.machine.evaluate(self.context(
            transition, actor_id="", actor_principal_id=""))
        self.assertEqual(result.reason_code, "MISSING_ACTOR_ID")

    def test_unverified_principal_fails_closed(self):
        transition = next(x for x in self.model["transitions"] if x["transition_id"] == "T017")
        result = self.machine.evaluate(self.context(
            transition, actor_principal_id=""))
        self.assertEqual(result.reason_code, "UNVERIFIED_ACTOR_IDENTITY")

    def test_missing_executor_identity_is_rejected(self):
        transition = next(x for x in self.model["transitions"] if x["transition_id"] == "T017")
        result = self.machine.evaluate(self.context(
            transition, executor_actor_id=None, executor_principal_id=None))
        self.assertEqual(result.reason_code, "MISSING_EXECUTOR_ID")

    def test_unauthorized_role_is_rejected(self):
        transition = next(x for x in self.model["transitions"] if x["transition_id"] == "T017")
        result = self.machine.evaluate(self.context(
            transition, actor_roles=frozenset(["EXECUTOR"])))
        self.assertEqual(result.reason_code, "UNAUTHORIZED_ROLE")

    def test_same_principal_review_is_rejected(self):
        transition = next(x for x in self.model["transitions"] if x["transition_id"] == "T017")
        result = self.machine.evaluate(self.context(
            transition, actor_principal_id="same", executor_principal_id="same"))
        self.assertEqual(result.reason_code, "SELF_APPROVAL_PROHIBITED")

    def test_real_stale_upstream_permits_passed_to_stale(self):
        transition = next(x for x in self.model["transitions"] if x["transition_id"] == "T025")
        result = self.machine.evaluate(self.context(
            transition, dependency_states={"ARTIFACT:UPSTREAM": "STALE"}))
        self.assertTrue(result.allowed, result.to_dict())

    def test_superseded_upstream_permits_passed_to_stale(self):
        transition = next(x for x in self.model["transitions"] if x["transition_id"] == "T025")
        result = self.machine.evaluate(self.context(
            transition, dependency_states={"ARTIFACT:UPSTREAM": "SUPERSEDED"}))
        self.assertTrue(result.allowed, result.to_dict())

    def test_flagged_pass_with_invalidated_upstream_becomes_stale(self):
        transition = next(x for x in self.model["transitions"] if x["transition_id"] == "T027")
        result = self.machine.evaluate(self.context(
            transition, dependency_states={"ARTIFACT:UPSTREAM": "STALE"}))
        self.assertTrue(result.allowed, result.to_dict())

    def test_passed_to_stale_without_evidence_is_rejected(self):
        transition = next(x for x in self.model["transitions"] if x["transition_id"] == "T025")
        result = self.machine.evaluate(self.context(
            transition, dependency_states={"ARTIFACT:UPSTREAM": "PASSED"}))
        self.assertEqual(result.reason_code, "MISSING_INVALIDATION_EVIDENCE")

    def test_verified_change_record_can_support_invalidation(self):
        transition = next(x for x in self.model["transitions"] if x["transition_id"] == "T025")
        result = self.machine.evaluate(self.context(
            transition,
            dependency_states={"ARTIFACT:UPSTREAM": "PASSED"},
            invalidation_evidence=frozenset(["UPSTREAM_CHECKSUM_CHANGED"])))
        self.assertTrue(result.allowed, result.to_dict())

    def test_stale_upstream_blocks_execution(self):
        transition = next(x for x in self.model["transitions"] if x["transition_id"] == "T006")
        result = self.machine.evaluate(self.context(
            transition, dependency_states={"ARTIFACT:UPSTREAM": "STALE"}))
        self.assertEqual(result.reason_code, "STALE_DEPENDENCY")

    def test_stale_upstream_blocks_review_passage(self):
        transition = next(x for x in self.model["transitions"] if x["transition_id"] == "T017")
        result = self.machine.evaluate(self.context(
            transition, dependency_states={"ARTIFACT:UPSTREAM": "STALE"}))
        self.assertEqual(result.reason_code, "STALE_DEPENDENCY")

    def test_undeclared_transition_is_denied(self):
        transition = next(x for x in self.model["transitions"] if x["transition_id"] == "T001")
        result = self.machine.evaluate(self.context(
            transition, current_state="DRAFT", requested_state="PASSED"))
        self.assertEqual(result.reason_code, "ILLEGAL_TRANSITION")

    def test_caller_cannot_omit_registry_condition(self):
        transition = next(x for x in self.model["transitions"] if x["transition_id"] == "T006")
        result = self.machine.evaluate(self.context(transition, facts=frozenset()))
        self.assertEqual(result.reason_code, "MISSING_REQUIRED_CONDITION")


if __name__ == "__main__":
    unittest.main()
