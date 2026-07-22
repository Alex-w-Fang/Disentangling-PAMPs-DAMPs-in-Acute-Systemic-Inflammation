"""Executable fail-closed task-state machine for P0-SG3-MS1.

The JSON-compatible YAML model is authoritative. This module enforces declared
edges, triggers, roles, conditions, artifacts, review events, blockers,
dependency currency, event records, and reviewer/executor separation.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

ACCEPTED_DEPENDENCY_STATES = {"PASSED", "PASSED_WITH_FLAGS"}
STALE_DEPENDENCY_STATES = {"STALE", "SUPERSEDED"}
REQUIRED_EVENT_CONTEXT_FIELDS = {
    "event_id",
    "attempt_id",
    "task_version",
    "input_artifact_versions",
}


@dataclass(frozen=True)
class TransitionResult:
    decision: str
    reason_code: str
    transition_id: str | None
    message: str
    missing_conditions: tuple[str, ...] = field(default_factory=tuple)
    missing_artifacts: tuple[str, ...] = field(default_factory=tuple)
    missing_review_events: tuple[str, ...] = field(default_factory=tuple)
    active_blocking_conditions: tuple[str, ...] = field(default_factory=tuple)
    event_record: Mapping[str, Any] | None = None

    @property
    def allowed(self) -> bool:
        return self.decision == "ALLOWED"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class TaskStateMachine:
    """Evaluate requested transitions against the machine-authoritative model."""

    validator_version = "2.0.0"

    def __init__(self, model: Mapping[str, Any]):
        self.model = dict(model)
        self.states = {entry["name"]: dict(entry) for entry in model["states"]}
        self.roles = {entry["name"] for entry in model["roles"]}
        self.transitions = [dict(entry) for entry in model["transitions"]]
        self.transitions_by_id = {
            transition["transition_id"]: transition
            for transition in self.transitions
        }
        if len(self.transitions_by_id) != len(self.transitions):
            raise ValueError("Duplicate transition_id values are prohibited")

    @classmethod
    def from_file(cls, path: str | Path) -> "TaskStateMachine":
        with Path(path).open("r", encoding="utf-8") as handle:
            model = json.load(handle)
        return cls(model)

    def transition(
        self,
        task_id: str,
        current_state: str,
        requested_state: str,
        actor_role: str,
        trigger: str,
        available_artifacts: Iterable[str],
        dependency_states: Mapping[str, str],
        review_events: Iterable[str],
        *,
        conditions: Iterable[str] = (),
        active_blocking_conditions: Iterable[str] = (),
        event_record: Mapping[str, Any] | None = None,
        actor_id: str | None = None,
        executor_id: str | None = None,
    ) -> TransitionResult:
        """Return ALLOWED or a fail-closed REJECTED result with a reason code."""

        if current_state not in self.states:
            return self._reject("UNKNOWN_CURRENT_STATE", None, current_state)
        if requested_state not in self.states:
            return self._reject("UNKNOWN_REQUESTED_STATE", None, requested_state)

        edge_candidates = [
            item
            for item in self.transitions
            if item["from_state"] == current_state
            and item["to_state"] == requested_state
        ]
        if not edge_candidates:
            return self._reject(
                "ILLEGAL_TRANSITION",
                None,
                f"{current_state}->{requested_state} is undeclared",
            )

        trigger_candidates = [
            item for item in edge_candidates if item["trigger"] == trigger
        ]
        if not trigger_candidates:
            return self._reject(
                "INVALID_TRIGGER",
                None,
                f"Trigger {trigger} is not valid for {current_state}->{requested_state}",
            )
        transition = trigger_candidates[0]
        transition_id = transition["transition_id"]

        if actor_role not in self.roles or actor_role not in transition["allowed_roles"]:
            return self._reject(
                "ROLE_NOT_ALLOWED",
                transition_id,
                f"Role {actor_role} cannot perform {transition_id}",
            )

        if (
            transition["transition_class"] == "REVIEW_DECISION"
            and self.model["self_approval_policy"]["prohibited"]
            and actor_id
            and executor_id
            and actor_id == executor_id
        ):
            return self._reject(
                "SELF_APPROVAL_PROHIBITED",
                transition_id,
                "Reviewer identity must differ from executor identity",
            )

        dependency_values = set(dependency_states.values())
        stale_dependencies = sorted(
            name
            for name, state in dependency_states.items()
            if state in STALE_DEPENDENCY_STATES
        )
        if stale_dependencies:
            return self._reject(
                "STALE_DEPENDENCY",
                transition_id,
                "One or more dependencies are stale or superseded: "
                + ",".join(stale_dependencies),
            )
        if (
            "dependencies_satisfied" in transition["required_conditions"]
            and dependency_values
            and not dependency_values.issubset(ACCEPTED_DEPENDENCY_STATES)
        ):
            return self._reject(
                "DEPENDENCY_NOT_ACCEPTED",
                transition_id,
                "All declared dependencies must be PASSED or PASSED_WITH_FLAGS",
            )

        active_blockers = sorted(
            set(active_blocking_conditions)
            & set(transition["blocking_conditions"])
        )
        if active_blockers:
            return TransitionResult(
                decision="REJECTED",
                reason_code="BLOCKING_CONDITION_PRESENT",
                transition_id=transition_id,
                message="Blocking conditions prevent the transition",
                active_blocking_conditions=tuple(active_blockers),
            )

        provided_conditions = set(conditions)
        missing_conditions = sorted(
            set(transition["required_conditions"]) - provided_conditions
        )
        if missing_conditions:
            return TransitionResult(
                decision="REJECTED",
                reason_code="MISSING_REQUIRED_CONDITION",
                transition_id=transition_id,
                message="Required conditions are absent",
                missing_conditions=tuple(missing_conditions),
            )

        provided_artifacts = set(available_artifacts)
        missing_artifacts = sorted(
            set(transition["required_artifacts"]) - provided_artifacts
        )
        if missing_artifacts:
            return TransitionResult(
                decision="REJECTED",
                reason_code="MISSING_REQUIRED_ARTIFACT",
                transition_id=transition_id,
                message="Required artifacts are absent",
                missing_artifacts=tuple(missing_artifacts),
            )

        provided_reviews = set(review_events)
        missing_reviews = sorted(
            set(transition["required_review_events"]) - provided_reviews
        )
        if missing_reviews:
            return TransitionResult(
                decision="REJECTED",
                reason_code="MISSING_REQUIRED_REVIEW",
                transition_id=transition_id,
                message="Required review events are absent",
                missing_review_events=tuple(missing_reviews),
            )

        if transition["event_record_required"] and event_record is None:
            return self._reject(
                "MISSING_EVENT_RECORD",
                transition_id,
                "A transition event context is required",
            )
        event_record = dict(event_record or {})
        missing_event_fields = sorted(
            REQUIRED_EVENT_CONTEXT_FIELDS - set(event_record)
        )
        if transition["event_record_required"] and missing_event_fields:
            return self._reject(
                "INVALID_EVENT_RECORD",
                transition_id,
                "Event context is missing: " + ",".join(missing_event_fields),
            )

        emitted_event = {
            "event_id": event_record["event_id"],
            "task_id": task_id,
            "transition_id": transition_id,
            "from_state": current_state,
            "to_state": requested_state,
            "trigger": trigger,
            "actor": {"id": actor_id, "role": actor_role},
            "executor_id": executor_id,
            "task_version": event_record["task_version"],
            "attempt_id": event_record["attempt_id"],
            "input_artifact_versions": event_record[
                "input_artifact_versions"
            ],
            "decision": "ALLOWED",
            "reason_code": "OK",
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        }
        return TransitionResult(
            decision="ALLOWED",
            reason_code="OK",
            transition_id=transition_id,
            message="Transition accepted",
            event_record=emitted_event,
        )

    @staticmethod
    def _reject(
        reason_code: str,
        transition_id: str | None,
        message: str,
    ) -> TransitionResult:
        return TransitionResult(
            decision="REJECTED",
            reason_code=reason_code,
            transition_id=transition_id,
            message=message,
        )


def evaluate_case(
    machine: TaskStateMachine,
    case: Mapping[str, Any],
) -> TransitionResult:
    """Evaluate one test-vector or request object."""

    return machine.transition(
        task_id=case["task_id"],
        current_state=case["current_state"],
        requested_state=case["requested_state"],
        actor_role=case["actor_role"],
        trigger=case["trigger"],
        available_artifacts=case.get("available_artifacts", ()),
        dependency_states=case.get("dependency_states", {}),
        review_events=case.get("review_events", ()),
        conditions=case.get("conditions", ()),
        active_blocking_conditions=case.get(
            "active_blocking_conditions", ()
        ),
        event_record=case.get("event_record"),
        actor_id=case.get("actor_id"),
        executor_id=case.get("executor_id"),
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--request", required=True, type=Path)
    arguments = parser.parse_args(argv)

    machine = TaskStateMachine.from_file(arguments.model)
    with arguments.request.open("r", encoding="utf-8") as handle:
        request = json.load(handle)
    result = evaluate_case(machine, request)
    print(json.dumps(result.to_dict(), indent=2))
    return 0 if result.allowed else 2


if __name__ == "__main__":
    raise SystemExit(main())
