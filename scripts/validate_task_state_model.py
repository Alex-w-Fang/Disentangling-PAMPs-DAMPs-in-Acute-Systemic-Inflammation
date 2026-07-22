from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VALIDATOR_VERSION = "2.0.0"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    arguments = parser.parse_args()
    root = arguments.root.resolve()
    phase = root / "00_project_definition_and_architecture"
    sys.path.insert(0, str(root / "src"))

    from control_plane.task_state_machine import (
        TaskStateMachine,
        evaluate_case,
    )

    model_path = (
        phase
        / "02_execution_contract"
        / "sg3_state_task_artifact_dependency"
        / "task_state_model.yaml"
    )
    machine = TaskStateMachine.from_file(model_path)
    legal = json.loads(
        (phase / "tests/test_vectors/legal_state_transitions.yaml")
        .read_text(encoding="utf-8")
    )["cases"]
    illegal = json.loads(
        (phase / "tests/test_vectors/illegal_state_transitions.yaml")
        .read_text(encoding="utf-8")
    )["cases"]

    failures: list[dict[str, Any]] = []
    legal_results = []
    legal_by_transition = {}
    for case in legal:
        result = evaluate_case(machine, case)
        legal_results.append(result)
        if result.transition_id:
            legal_by_transition[result.transition_id] = case
        if not result.allowed:
            failures.append(
                {
                    "group": "legal",
                    "case_id": case["case_id"],
                    "expected": "ALLOWED:OK",
                    "actual": f"{result.decision}:{result.reason_code}",
                }
            )

    illegal_results = []
    for case in illegal:
        result = evaluate_case(machine, case)
        illegal_results.append(result)
        if (
            result.decision != case["expected_decision"]
            or result.reason_code != case["expected_reason_code"]
        ):
            failures.append(
                {
                    "group": "illegal",
                    "case_id": case["case_id"],
                    "expected": (
                        f"{case['expected_decision']}:"
                        f"{case['expected_reason_code']}"
                    ),
                    "actual": f"{result.decision}:{result.reason_code}",
                }
            )

    def scenario(name: str, transition_ids: list[str]) -> dict[str, Any]:
        scenario_failures = []
        for transition_id in transition_ids:
            case = legal_by_transition[transition_id]
            result = evaluate_case(machine, case)
            if not result.allowed:
                scenario_failures.append(
                    {
                        "transition_id": transition_id,
                        "reason_code": result.reason_code,
                    }
                )
        if scenario_failures:
            failures.append(
                {
                    "group": name,
                    "case_id": name,
                    "expected": "all transitions ALLOWED",
                    "actual": scenario_failures,
                }
            )
        return {
            "total": len(transition_ids),
            "passed": len(transition_ids) - len(scenario_failures),
            "failed": len(scenario_failures),
            "transition_ids": transition_ids,
        }

    correction = scenario(
        "correction_cycle",
        ["T006", "T009", "T019", "T022", "T006", "T009", "T017"],
    )
    staleness = scenario(
        "staleness_cycle",
        ["T025", "T032", "T006", "T009", "T017"],
    )
    supersession = scenario("supersession", ["T026"])
    terminal_case = next(
        item for item in illegal if item["case_id"] == "I012"
    )
    terminal_result = evaluate_case(machine, terminal_case)
    supersession["total"] += 1
    if terminal_result.reason_code == "ILLEGAL_TRANSITION":
        supersession["passed"] += 1
    else:
        supersession["failed"] += 1
        failures.append(
            {
                "group": "supersession",
                "case_id": "I012",
                "expected": "ILLEGAL_TRANSITION",
                "actual": terminal_result.reason_code,
            }
        )

    role_cases = [
        (case, result)
        for case, result in zip(illegal, illegal_results)
        if case["expected_reason_code"]
        in {"ROLE_NOT_ALLOWED", "SELF_APPROVAL_PROHIBITED"}
    ]
    role_failed = sum(
        result.reason_code != case["expected_reason_code"]
        for case, result in role_cases
    )

    state_names = {entry["name"] for entry in machine.model["states"]}
    required_states = {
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
    declared_ids = set(machine.transitions_by_id)
    covered_ids = {
        result.transition_id for result in legal_results if result.transition_id
    }
    structural_failures = []
    if state_names != required_states:
        structural_failures.append("required_state_set_mismatch")
    if declared_ids != covered_ids:
        structural_failures.append("legal_transition_coverage_mismatch")
    if machine.model.get("default_transition_policy") != "DENY_UNDECLARED":
        structural_failures.append("default_deny_policy_missing")
    if structural_failures:
        failures.append(
            {
                "group": "structure",
                "case_id": "STRUCTURE",
                "expected": "all structural checks pass",
                "actual": structural_failures,
            }
        )

    status = "PASS" if not failures else "FAIL"
    report = {
        "artifact_id": "P0-SG3-MS1-A6",
        "artifact_type": "task_state_validation_report",
        "schema_version": "2.0.0",
        "producer_task": "P0-SG3-MS1",
        "validation_status": status,
        "automated_validation_status": status,
        "state_count": len(state_names),
        "transition_count": len(machine.transitions),
        "legal_transition_tests": {
            "total": len(legal_results),
            "passed": sum(item.allowed for item in legal_results),
            "failed": sum(not item.allowed for item in legal_results),
        },
        "illegal_transition_tests": {
            "total": len(illegal_results),
            "passed": sum(
                result.reason_code == case["expected_reason_code"]
                for case, result in zip(illegal, illegal_results)
            ),
            "failed": sum(
                result.reason_code != case["expected_reason_code"]
                for case, result in zip(illegal, illegal_results)
            ),
        },
        "role_restriction_tests": {
            "total": len(role_cases),
            "passed": len(role_cases) - role_failed,
            "failed": role_failed,
            "self_approval_rejected": any(
                result.reason_code == "SELF_APPROVAL_PROHIBITED"
                for _, result in role_cases
            ),
        },
        "correction_cycle_tests": correction,
        "staleness_tests": staleness,
        "supersession_tests": supersession,
        "structural_checks": {
            "required_state_set_exact": state_names == required_states,
            "all_declared_transitions_covered": declared_ids == covered_ids,
            "undeclared_transitions_denied_by_default": (
                machine.model.get("default_transition_policy")
                == "DENY_UNDECLARED"
            ),
            "event_schema_present": (
                phase / "schemas/task_state_transition_event.schema.json"
            ).is_file(),
            "executable_engine_present": (
                root / "src/control_plane/task_state_machine.py"
            ).is_file(),
            "unit_tests_present": (
                root / "tests/unit/test_task_state_machine.py"
            ).is_file(),
        },
        "failures": failures,
        "warnings": [
            {
                "code": "PROVISIONAL_ROLE_AUTHORITY",
                "message": (
                    "Role identifiers are enforced provisionally pending "
                    "P0-SG5-MS1."
                ),
            },
            {
                "code": "PROVISIONAL_STALENESS_DETAIL",
                "message": (
                    "MS1 lifecycle edges are enforced; detailed propagation "
                    "semantics remain pending P0-SG3-MS5."
                ),
            },
            {
                "code": "INDEPENDENT_REVIEW_PENDING",
                "message": (
                    "Automated PASS does not constitute P0-SG3-MS1 PASS."
                ),
            },
        ],
        "validator_version": VALIDATOR_VERSION,
        "engine_version": machine.validator_version,
        "validated_at": datetime.now(timezone.utc).isoformat(),
        "independent_review_status": "PENDING",
        "task_state_after_validation": (
            "AWAITING_REVIEW" if status == "PASS" else "FAILED"
        ),
        "scope_assertions": {
            "real_evidence_processed": False,
            "dataset_specific_logic_executed": False,
            "synthetic_fixture_execution_performed": False,
        },
    }
    report_path = phase / "reports/task_state_validation.json"
    report_path.write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "validation_status": status,
                "state_count": report["state_count"],
                "transition_count": report["transition_count"],
                "legal_tests": report["legal_transition_tests"],
                "illegal_tests": report["illegal_transition_tests"],
                "role_tests": report["role_restriction_tests"],
                "correction_cycle": correction,
                "staleness": staleness,
                "supersession": supersession,
            }
        )
    )
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
