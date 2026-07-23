from __future__ import annotations

import copy
import unittest
from pathlib import Path

from control_plane.validation import SchemaRegistry


ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = ROOT / "00_project_definition_and_architecture" / "schemas"


class TransitionEventSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = SchemaRegistry(SCHEMAS)

    @staticmethod
    def event(decision: str = "ALLOWED", reason_code: str = "OK") -> dict:
        return {
            "event_id": "EVENT-001",
            "task_id": "P0-SG3-MS1",
            "transition_id": "T017",
            "from_state": "AWAITING_REVIEW",
            "to_state": "PASSED",
            "trigger": "REQUIRED_REVIEWS_APPROVED",
            "actor": {
                "id": "reviewer-1",
                "asserted_role": "TECHNICAL_STATISTICAL_REVIEWER",
                "principal_id": "principal-reviewer",
                "key_id": "reviewer-ed25519-v1",
                "roles": ["TECHNICAL_STATISTICAL_REVIEWER"],
                "signature": "A" * 88,
            },
            "executor_id": "executor-1",
            "executor_principal_id": "principal-executor",
            "task_version": "1.0.0",
            "attempt_id": "ATTEMPT-001",
            "input_artifact_versions": [
                {"artifact_id": "INPUT-001", "version": "1.0.0"}
            ],
            "decision": decision,
            "reason_code": reason_code,
            "idempotency_key": "IDEMPOTENCY-001",
            "request_hash": "a" * 64,
            "recorded_at": "2026-07-22T18:00:00+00:00",
        }

    def assert_invalid(self, mutate):
        document = copy.deepcopy(self.event())
        mutate(document)
        self.assertTrue(
            self.registry.validate("task_state_transition_event.schema.json", document)
        )

    def test_valid_allowed_event_passes(self):
        self.assertEqual(
            self.registry.validate(
                "task_state_transition_event.schema.json", self.event()
            ),
            [],
        )

    def test_valid_rejected_event_passes(self):
        self.assertEqual(
            self.registry.validate(
                "task_state_transition_event.schema.json",
                self.event("REJECTED", "SELF_APPROVAL_PROHIBITED"),
            ),
            [],
        )

    def test_missing_actor_id_fails(self):
        self.assert_invalid(lambda value: value["actor"].pop("id"))

    def test_null_actor_id_fails(self):
        self.assert_invalid(lambda value: value["actor"].update(id=None))

    def test_empty_actor_id_fails(self):
        self.assert_invalid(lambda value: value["actor"].update(id=""))

    def test_missing_executor_id_for_review_fails(self):
        self.assert_invalid(lambda value: value.update(executor_id=None))

    def test_malformed_timestamp_fails(self):
        self.assert_invalid(lambda value: value.update(recorded_at="not-a-time"))

    def test_unknown_state_fails(self):
        self.assert_invalid(lambda value: value.update(from_state="DONE"))

    def test_unknown_decision_fails(self):
        self.assert_invalid(lambda value: value.update(decision="MAYBE"))

    def test_unknown_reason_code_fails(self):
        self.assert_invalid(lambda value: value.update(reason_code="MADE_UP"))

    def test_missing_previous_state_fails(self):
        self.assert_invalid(lambda value: value.pop("from_state"))

    def test_missing_requested_state_fails(self):
        self.assert_invalid(lambda value: value.pop("to_state"))

    def test_unexpected_additional_field_fails(self):
        self.assert_invalid(lambda value: value.update(unexpected=True))


if __name__ == "__main__":
    unittest.main()
