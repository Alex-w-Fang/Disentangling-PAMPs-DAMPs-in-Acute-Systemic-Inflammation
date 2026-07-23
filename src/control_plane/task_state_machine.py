"""Pure fail-closed evaluator used only with registry-derived transition context."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from .errors import Decision


ACCEPTED_DEPENDENCY_STATES = {"PASSED", "PASSED_WITH_FLAGS"}
STALE_DEPENDENCY_STATES = {"STALE", "SUPERSEDED"}
VERIFIED_INVALIDATION_EVIDENCE = {
    "VALID_INVALIDATION_EVENT",
    "VALID_SUPERSESSION_RECORD",
    "UPSTREAM_VERSION_CHANGED",
    "UPSTREAM_CHECKSUM_CHANGED",
}
REQUIRED_EVENT_CONTEXT_FIELDS = {
    "event_id",
    "attempt_id",
    "task_version",
    "input_artifact_versions",
}


@dataclass(frozen=True)
class TransitionContext:
    task_id: str
    current_state: str
    requested_state: str
    trigger: str
    actor_id: str
    actor_principal_id: str
    actor_roles: frozenset[str]
    facts: frozenset[str]
    artifact_types: frozenset[str]
    review_events: frozenset[str]
    dependency_states: Mapping[str, str]
    invalidation_evidence: frozenset[str] = field(default_factory=frozenset)
    blockers: frozenset[str] = field(default_factory=frozenset)
    executor_actor_id: str | None = None
    executor_principal_id: str | None = None
    event_context: Mapping[str, Any] = field(default_factory=dict)


class TaskStateMachine:
    """Evaluate a transition after the service resolves all trusted evidence."""

    validator_version = "3.1.0"

    def __init__(self, model: Mapping[str, Any]):
        self.model = dict(model)
        self.states = {entry["name"]: dict(entry) for entry in model["states"]}
        self.roles = {entry["name"] for entry in model["roles"]}
        self.transitions = [dict(entry) for entry in model["transitions"]]
        transition_ids = [item["transition_id"] for item in self.transitions]
        if len(transition_ids) != len(set(transition_ids)):
            raise ValueError("Duplicate transition_id values are prohibited")

    @classmethod
    def from_file(cls, path: str | Path) -> "TaskStateMachine":
        with Path(path).open("r", encoding="utf-8") as handle:
            return cls(json.load(handle))

    def evaluate(self, context: TransitionContext) -> Decision:
        if not context.actor_id:
            return Decision.rejected(
                "MISSING_ACTOR_ID",
                "A nonempty authenticated actor identifier is required",
                object_id=context.task_id,
            )
        if not context.actor_principal_id:
            return Decision.rejected(
                "UNVERIFIED_ACTOR_IDENTITY",
                "The actor is not bound to a verified principal",
                object_id=context.task_id,
            )
        if context.current_state not in self.states:
            return self._reject("UNKNOWN_CURRENT_STATE", context, None)
        if context.requested_state not in self.states:
            return self._reject("UNKNOWN_REQUESTED_STATE", context, None)

        edges = [
            transition
            for transition in self.transitions
            if transition["from_state"] == context.current_state
            and transition["to_state"] == context.requested_state
        ]
        if not edges:
            return self._reject("ILLEGAL_TRANSITION", context, None)
        candidates = [item for item in edges if item["trigger"] == context.trigger]
        if not candidates:
            return self._reject("INVALID_TRIGGER", context, None)
        transition = candidates[0]
        transition_id = transition["transition_id"]

        valid_actor_roles = context.actor_roles & self.roles
        allowed_roles = set(transition["allowed_roles"])
        if not valid_actor_roles.intersection(allowed_roles):
            return self._reject("UNAUTHORIZED_ROLE", context, transition_id)

        if transition["transition_class"] == "REVIEW_DECISION":
            if not context.executor_actor_id:
                return self._reject("MISSING_EXECUTOR_ID", context, transition_id)
            if not context.executor_principal_id:
                return self._reject("UNVERIFIED_ACTOR_IDENTITY", context, transition_id)
            if context.actor_principal_id == context.executor_principal_id:
                return self._reject("SELF_APPROVAL_PROHIBITED", context, transition_id)

        dependency_values = set(context.dependency_states.values())
        invalidation_transition = (
            context.requested_state == "STALE"
            and context.trigger == "DEPENDENCY_INVALIDATED"
        )
        if invalidation_transition:
            invalidating_dependencies = {
                dependency_id
                for dependency_id, state in context.dependency_states.items()
                if state in STALE_DEPENDENCY_STATES
            }
            verified_evidence = (
                context.invalidation_evidence & VERIFIED_INVALIDATION_EVIDENCE
            )
            if not invalidating_dependencies and not verified_evidence:
                return Decision.rejected(
                    "MISSING_INVALIDATION_EVIDENCE",
                    "Staleness requires an invalidated dependency or verified change record",
                    object_id=context.task_id,
                    transition_id=transition_id,
                )
        dependency_currency_is_required = (
            not invalidation_transition
            and context.requested_state in {
                "READY", "RUNNING", "AWAITING_REVIEW", "PASSED", "PASSED_WITH_FLAGS"
            }
        )
        if dependency_currency_is_required:
            stale = sorted(
                dependency_id
                for dependency_id, state in context.dependency_states.items()
                if state in STALE_DEPENDENCY_STATES
            )
            if stale:
                return Decision.rejected(
                    "STALE_DEPENDENCY",
                    "One or more authoritative dependencies are stale or superseded",
                    object_id=context.task_id,
                    transition_id=transition_id,
                    details={"stale_dependencies": stale},
                )
            if dependency_values and not dependency_values.issubset(
                ACCEPTED_DEPENDENCY_STATES
            ):
                return self._reject("DEPENDENCY_NOT_ACCEPTED", context, transition_id)

        active_blockers = sorted(
            set(context.blockers).intersection(transition["blocking_conditions"])
        )
        if active_blockers:
            return Decision.rejected(
                "BLOCKING_CONDITION_PRESENT",
                "An authoritative blocking condition prevents this transition",
                object_id=context.task_id,
                transition_id=transition_id,
                details={"active_blockers": active_blockers},
            )

        missing_conditions = sorted(
            set(transition["required_conditions"]) - set(context.facts)
        )
        if missing_conditions:
            return Decision.rejected(
                "MISSING_REQUIRED_CONDITION",
                "Required registry-backed conditions are not satisfied",
                object_id=context.task_id,
                transition_id=transition_id,
                details={"missing_conditions": missing_conditions},
            )

        missing_artifacts = sorted(
            set(transition["required_artifacts"]) - set(context.artifact_types)
        )
        if missing_artifacts:
            return Decision.rejected(
                "MISSING_REQUIRED_ARTIFACT",
                "Required validated artifact types are absent",
                object_id=context.task_id,
                transition_id=transition_id,
                details={"missing_artifacts": missing_artifacts},
            )

        missing_reviews = sorted(
            set(transition["required_review_events"]) - set(context.review_events)
        )
        if missing_reviews:
            return Decision.rejected(
                "MISSING_REQUIRED_REVIEW",
                "Required signed review events are absent",
                object_id=context.task_id,
                transition_id=transition_id,
                details={"missing_review_events": missing_reviews},
            )

        if transition["event_record_required"]:
            if not context.event_context:
                return Decision.rejected(
                    "MISSING_EVENT_RECORD",
                    "A transition event context is required",
                    object_id=context.task_id,
                    transition_id=transition_id,
                )
            missing_fields = sorted(
                REQUIRED_EVENT_CONTEXT_FIELDS - set(context.event_context)
            )
            if missing_fields:
                return Decision.rejected(
                    "INVALID_EVENT_RECORD",
                    "The transition event context is incomplete",
                    object_id=context.task_id,
                    transition_id=transition_id,
                    details={"missing_event_fields": missing_fields},
                )

        return Decision.allowed_result(
            "Transition accepted by the authoritative state model",
            object_id=context.task_id,
            transition_id=transition_id,
        )

    @staticmethod
    def _reject(
        reason_code: str,
        context: TransitionContext,
        transition_id: str | None,
    ) -> Decision:
        return Decision.rejected(
            reason_code,
            f"Transition rejected: {reason_code}",
            object_id=context.task_id,
            transition_id=transition_id,
        )
