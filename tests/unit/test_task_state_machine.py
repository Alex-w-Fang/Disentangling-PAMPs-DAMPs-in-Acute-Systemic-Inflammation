from __future__ import annotations

import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PHASE = ROOT / "00_project_definition_and_architecture"
sys.path.insert(0, str(ROOT / "src"))

from control_plane.task_state_machine import (  # noqa: E402
    TaskStateMachine,
    evaluate_case,
)


class TaskStateMachineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.model_path = (
            PHASE
            / "02_execution_contract"
            / "sg3_state_task_artifact_dependency"
            / "task_state_model.yaml"
        )
        cls.machine = TaskStateMachine.from_file(cls.model_path)
        cls.model = cls.machine.model
        cls.legal = json.loads(
            (PHASE / "tests/test_vectors/legal_state_transitions.yaml")
            .read_text(encoding="utf-8")
        )["cases"]
        cls.illegal = json.loads(
            (PHASE / "tests/test_vectors/illegal_state_transitions.yaml")
            .read_text(encoding="utf-8")
        )["cases"]
        cls.legal_by_transition = {}
        for case in cls.legal:
            result = evaluate_case(cls.machine, case)
            cls.legal_by_transition[result.transition_id] = case

    def test_required_states_and_semantics(self) -> None:
        required = {
            "DRAFT",
            "NOT_READY",
            "READY",
            "RUNNING",
            "BLOCKED",
            "AWAITING_REVIEW",
            "CORRECTION_REQUIRED",
            "PASSED",
            "PASSED_WITH_FLAGS",
            "FAILED",
            "STALE",
            "SUPERSEDED",
            "CANCELLED",
        }
        self.assertEqual(required, set(self.machine.states))
        for state in self.machine.states.values():
            for field in (
                "description",
                "executable",
                "reviewable",
                "success_state",
                "invalidatable",
                "terminal",
                "allowed_outgoing_transitions",
            ):
                self.assertIn(field, state)
        self.assertFalse(self.machine.states["DRAFT"]["executable"])
        self.assertTrue(self.machine.states["READY"]["executable"])
        self.assertTrue(self.machine.states["AWAITING_REVIEW"]["reviewable"])
        self.assertTrue(self.machine.states["PASSED"]["success_state"])
        self.assertTrue(self.machine.states["PASSED"]["invalidatable"])

    def test_required_provisional_roles_present(self) -> None:
        required = {
            "EXECUTOR",
            "AUTOMATED_VALIDATOR",
            "SCIENTIFIC_REVIEWER",
            "TECHNICAL_STATISTICAL_REVIEWER",
            "GOVERNANCE_SECURITY_REVIEWER",
            "RC_AUTHORITY",
        }
        self.assertTrue(required.issubset(self.machine.roles))
        self.assertEqual(
            "PROVISIONAL_PENDING_P0-SG5-MS1",
            self.model["role_authority"]["status"],
        )

    def test_all_declared_legal_transitions_are_allowed(self) -> None:
        self.assertEqual(len(self.machine.transitions), len(self.legal))
        covered = set()
        failures = []
        for case in self.legal:
            result = evaluate_case(self.machine, case)
            covered.add(result.transition_id)
            if not result.allowed:
                failures.append(
                    (case["case_id"], result.reason_code, result.message)
                )
        self.assertFalse(failures, failures)
        self.assertEqual(set(self.machine.transitions_by_id), covered)

    def test_all_negative_vectors_are_rejected_for_expected_reason(self) -> None:
        failures = []
        for case in self.illegal:
            result = evaluate_case(self.machine, case)
            if (
                result.decision != case["expected_decision"]
                or result.reason_code != case["expected_reason_code"]
            ):
                failures.append(
                    (
                        case["case_id"],
                        case["expected_reason_code"],
                        result.reason_code,
                    )
                )
        self.assertFalse(failures, failures)

    def test_undeclared_edges_are_denied_by_default(self) -> None:
        declared = {
            (item["from_state"], item["to_state"])
            for item in self.machine.transitions
        }
        denied = 0
        for current in self.machine.states:
            for requested in self.machine.states:
                if (current, requested) in declared:
                    continue
                result = self.machine.transition(
                    task_id="P0-TEST-TASK",
                    current_state=current,
                    requested_state=requested,
                    actor_role="EXECUTOR",
                    trigger="UNDECLARED_TRIGGER",
                    available_artifacts=(),
                    dependency_states={},
                    review_events=(),
                    event_record={
                        "event_id": "EVT-DENY",
                        "attempt_id": "ATTEMPT-DENY",
                        "task_version": "1.0.0",
                        "input_artifact_versions": [],
                    },
                    actor_id="executor-1",
                    executor_id="executor-1",
                )
                self.assertEqual("ILLEGAL_TRANSITION", result.reason_code)
                denied += 1
        self.assertGreater(denied, 0)

    def _assert_sequence_allowed(self, transition_ids: list[str]) -> None:
        for transition_id in transition_ids:
            result = evaluate_case(
                self.machine, self.legal_by_transition[transition_id]
            )
            self.assertTrue(
                result.allowed,
                (transition_id, result.reason_code, result.message),
            )

    def test_correction_cycle(self) -> None:
        self._assert_sequence_allowed(
            ["T006", "T009", "T019", "T022", "T006", "T009", "T017"]
        )

    def test_staleness_rerun_cycle(self) -> None:
        self._assert_sequence_allowed(
            ["T025", "T032", "T006", "T009", "T017"]
        )

    def test_supersession_is_audit_terminal_state(self) -> None:
        self._assert_sequence_allowed(["T026"])
        request = dict(self.legal_by_transition["T006"])
        request["current_state"] = "SUPERSEDED"
        result = evaluate_case(self.machine, request)
        self.assertEqual("ILLEGAL_TRANSITION", result.reason_code)
        self.assertEqual([], self.machine.states["SUPERSEDED"][
            "allowed_outgoing_transitions"
        ])

    def test_executor_cannot_self_approve(self) -> None:
        case = next(
            item for item in self.illegal if item["case_id"] == "I016"
        )
        result = evaluate_case(self.machine, case)
        self.assertEqual("SELF_APPROVAL_PROHIBITED", result.reason_code)

    def test_transition_event_matches_required_schema_surface(self) -> None:
        schema = json.loads(
            (PHASE / "schemas/task_state_transition_event.schema.json")
            .read_text(encoding="utf-8")
        )
        result = evaluate_case(
            self.machine, self.legal_by_transition["T006"]
        )
        self.assertTrue(result.allowed)
        self.assertTrue(
            set(schema["required"]).issubset(result.event_record)
        )
        self.assertEqual("ALLOWED", result.event_record["decision"])

    def test_transition_table_is_exact_view_of_model(self) -> None:
        path = (
            PHASE
            / "02_execution_contract"
            / "sg3_state_task_artifact_dependency"
            / "task_state_transition_table.csv"
        )
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(self.machine.transitions), len(rows))
        by_id = {row["transition_id"]: row for row in rows}
        for item in self.machine.transitions:
            row = by_id[item["transition_id"]]
            self.assertEqual(item["from_state"], row["from_state"])
            self.assertEqual(item["to_state"], row["to_state"])
            self.assertEqual(item["trigger"], row["trigger"])
            self.assertEqual(
                ";".join(item["allowed_roles"]), row["allowed_role"]
            )


if __name__ == "__main__":
    unittest.main()
