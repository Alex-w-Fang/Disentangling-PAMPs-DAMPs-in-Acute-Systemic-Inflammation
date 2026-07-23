"""Generate the coupled Wave A schemas, policies, templates, fixtures, and reports."""

from __future__ import annotations

import json
import csv
import io
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
P0 = ROOT / "00_project_definition_and_architecture"
SCHEMAS = P0 / "schemas"
POLICIES = P0 / "policies"
TEMPLATES = P0 / "templates"
FIXTURES = P0 / "tests" / "fixtures"
VECTORS = P0 / "tests" / "test_vectors"
REPORTS = P0 / "reports"
REVIEWS = P0 / "reviews"
SG3 = P0 / "02_execution_contract" / "sg3_state_task_artifact_dependency"
SG5 = P0 / "03_governance" / "sg5_review_lock_change_recovery"

STATES = ["DRAFT", "NOT_READY", "READY", "RUNNING", "BLOCKED", "AWAITING_REVIEW",
          "CORRECTION_REQUIRED", "PASSED", "PASSED_WITH_FLAGS", "FAILED", "STALE",
          "SUPERSEDED", "CANCELLED"]
ROLES = ["EXECUTOR", "AUTOMATED_VALIDATOR", "SCIENTIFIC_REVIEWER",
         "TECHNICAL_STATISTICAL_REVIEWER", "GOVERNANCE_SECURITY_REVIEWER",
         "RC_AUTHORITY", "SYSTEM_ORCHESTRATOR"]
REASON_CODES = [
    "OK", "MISSING_ACTOR_ID", "MISSING_EXECUTOR_ID", "SELF_APPROVAL_PROHIBITED",
    "UNAUTHORIZED_ROLE", "UNVERIFIED_ACTOR_IDENTITY", "UNKNOWN_CURRENT_STATE",
    "UNKNOWN_REQUESTED_STATE", "ILLEGAL_TRANSITION", "INVALID_TRIGGER",
    "MISSING_INVALIDATION_EVIDENCE", "STALE_DEPENDENCY", "DEPENDENCY_NOT_ACCEPTED",
    "BLOCKING_CONDITION_PRESENT", "MISSING_REQUIRED_CONDITION",
    "MISSING_REQUIRED_ARTIFACT", "MISSING_REQUIRED_REVIEW", "MISSING_EVENT_RECORD",
    "INVALID_EVENT_RECORD", "UNKNOWN_TASK", "CONCURRENT_STATE_MODIFICATION",
    "AUDIT_EXPORT_PENDING",
]
REVIEW_TRIGGERS = [
    "REQUIRED_REVIEWS_APPROVED", "REQUIRED_REVIEWS_APPROVED_WITH_FLAGS",
    "REVIEW_REQUIRES_CORRECTION", "REVIEW_CONFIRMS_BLOCKING_FAILURE",
]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_yaml(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(value, sort_keys=False, allow_unicode=True), encoding="utf-8")


def write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value.strip() + "\n", encoding="utf-8")


def object_schema(title: str, required: list[str], properties: dict[str, Any]) -> dict[str, Any]:
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "title": title,
            "type": "object", "additionalProperties": False,
            "required": required, "properties": properties}


def schemas() -> dict[str, dict[str, Any]]:
    string_list = {"type": "array", "items": {"type": "string"}, "uniqueItems": True}
    role_list = {"type": "array", "items": {"enum": ROLES}, "uniqueItems": True}
    task_fields = {
        "task_id": {"type": "string", "pattern": "^[A-Z0-9][A-Z0-9._-]+$"},
        "title": {"type": "string", "minLength": 3}, "phase": {"type": "string"},
        "step_group": {"type": "string"}, "scientific_purpose": {"type": "string", "minLength": 10},
        "depends_on": string_list, "consumes": string_list, "produces": string_list,
        "invalidates": string_list, "input_selector": {"type": "object"},
        "preconditions": string_list, "operation": {"type": "object", "minProperties": 1},
        "acceptance_criteria": {"type": "array", "items": {"type": "string"}, "minItems": 1},
        "blocking_conditions": string_list, "allowed_flags": string_list,
        "risk_class": {"enum": ["STANDARD", "ELEVATED", "GATE_CRITICAL"]},
        "executor_role": {"enum": ROLES}, "reviewer_role": role_list, "approval_role": role_list,
        "retry_policy": {"type": "object", "required": ["maximum_attempts", "retryable_errors"],
                         "properties": {"maximum_attempts": {"type": "integer", "minimum": 1},
                                        "retryable_errors": string_list}, "additionalProperties": False},
        "checkpoint_policy": {"type": "object", "required": ["enabled"],
                              "properties": {"enabled": {"type": "boolean"},
                                             "boundaries": string_list}, "additionalProperties": False},
        "idempotency_key": {"type": "string", "minLength": 3},
        "resource_limits": {"type": "object"},
        "security_classification": {"enum": ["PUBLIC", "INTERNAL", "RESTRICTED"]},
        "status": {"enum": STATES},
        "artifact_version": {"type": "string", "pattern": "^[0-9]+\\.[0-9]+\\.[0-9]+$"},
    }
    task = object_schema("Executable task contract", list(task_fields), task_fields)
    artifact_fields = {
        "artifact_id": {"type": "string", "pattern": "^[A-Z0-9][A-Z0-9._-]+$"},
        "artifact_type": {"type": "string", "minLength": 2},
        "schema_version": {"type": "string", "pattern": "^[0-9]+\\.[0-9]+\\.[0-9]+$"},
        "producer_task": {"type": ["string", "null"]}, "consumer_tasks": string_list,
        "path": {"type": "string", "minLength": 1}, "format": {"type": "string"},
        "schema_ref": {"type": ["string", "null"]}, "required_fields": string_list,
        "source_artifact_hashes": {"type": "object", "additionalProperties": {
            "type": "string", "pattern": "^[a-fA-F0-9]{64}$"}},
        "content_checksum": {"type": "string", "pattern": "^[a-fA-F0-9]{64}$"},
        "provenance_record": {"type": "object", "minProperties": 1},
        "validation_procedure": {"type": "object", "minProperties": 1},
        "retention_rule": {"type": "string", "minLength": 2},
        "sensitivity_classification": {"enum": ["PUBLIC", "INTERNAL", "RESTRICTED"]},
        "version": {"type": "string", "pattern": "^[0-9]+\\.[0-9]+\\.[0-9]+$"},
        "status": {"enum": ["DRAFT", "VALIDATED", "LOCKED", "STALE", "SUPERSEDED", "REJECTED"]},
    }
    artifact = object_schema("Artifact version contract", list(artifact_fields), artifact_fields)
    edge_fields = {
        "edge_id": {"type": "string", "minLength": 3},
        "source_kind": {"enum": ["TASK", "ARTIFACT"]}, "source_id": {"type": "string"},
        "source_version": {"type": ["string", "null"]},
        "target_kind": {"enum": ["TASK", "ARTIFACT"]}, "target_id": {"type": "string"},
        "target_version": {"type": ["string", "null"]},
        "edge_type": {"enum": ["TASK_DEPENDS_ON_TASK", "TASK_CONSUMES_ARTIFACT",
                                  "ARTIFACT_DERIVED_FROM_ARTIFACT"]},
        "materiality": {"enum": ["MATERIAL", "NONMATERIAL"]},
    }
    edge = object_schema("Dependency edge", list(edge_fields), edge_fields)
    lock_fields = {
        "lock_id": {"type": "string"}, "artifact_id": {"type": "string"},
        "version": {"type": "string"}, "checksum": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
        "git_commit": {"type": "string", "pattern": "^[a-f0-9]{40}$"},
        "actor_id": {"type": "string"}, "principal_id": {"type": "string"},
        "key_id": {"type": "string"}, "event_id": {"type": "string"},
        "locked_at": {"type": "string", "format": "date-time"},
    }
    lock = object_schema("Immutable artifact lock", list(lock_fields), lock_fields)
    super_fields = {
        "supersession_id": {"type": "string"}, "artifact_id": {"type": "string"},
        "old_version": {"type": "string"}, "new_version": {"type": "string"},
        "rationale": {"type": "string", "minLength": 10}, "actor_id": {"type": "string"},
        "principal_id": {"type": "string"}, "key_id": {"type": "string"},
        "event_id": {"type": "string"}, "created_at": {"type": "string", "format": "date-time"},
    }
    supersession = object_schema("Artifact supersession", list(super_fields), super_fields)
    review_fields = {
        "review_id": {"type": "string"}, "subject_kind": {"enum": ["TASK", "ARTIFACT", "WAVE"]},
        "subject_id": {"type": "string"}, "subject_version": {"type": ["string", "null"]},
        "event_type": {"type": "string"},
        "verdict": {"enum": ["APPROVED", "APPROVED_WITH_FLAGS", "CORRECTION_REQUIRED", "REJECTED"]},
        "actor_id": {"type": "string"}, "principal_id": {"type": "string"},
        "role_name": {"enum": ROLES}, "key_id": {"type": "string"},
        "rationale": {"type": "string", "minLength": 10},
        "signature": {"type": "string", "minLength": 20},
    }
    review = object_schema("Signed review", list(review_fields), review_fields)
    event_fields = {
        "event_id": {"type": "string", "minLength": 1},
        "task_id": {"type": "string", "minLength": 1},
        "transition_id": {"type": ["string", "null"]}, "from_state": {"enum": STATES},
        "to_state": {"enum": STATES}, "trigger": {"type": "string", "minLength": 1},
        "actor": {"type": "object", "additionalProperties": False,
            "required": ["id", "asserted_role", "principal_id", "key_id", "roles", "signature"],
            "properties": {"id": {"type": "string", "minLength": 1},
                "asserted_role": {"enum": ROLES},
                "principal_id": {"type": "string", "minLength": 1},
                "key_id": {"type": "string", "minLength": 1},
                "roles": role_list, "signature": {"type": "string", "minLength": 20}}},
        "executor_id": {"type": ["string", "null"], "minLength": 1},
        "executor_principal_id": {"type": ["string", "null"], "minLength": 1},
        "task_version": {"type": "string", "minLength": 1},
        "attempt_id": {"type": "string", "minLength": 1},
        "input_artifact_versions": {"type": "array", "items": {
            "anyOf": [{"type": "string", "minLength": 1}, {
                "type": "object", "additionalProperties": False,
                "required": ["artifact_id", "version"],
                "properties": {"artifact_id": {"type": "string", "minLength": 1},
                               "version": {"type": "string", "minLength": 1}}}]}},
        "decision": {"enum": ["ALLOWED", "REJECTED"]},
        "reason_code": {"enum": REASON_CODES},
        "idempotency_key": {"type": "string", "minLength": 1},
        "request_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
        "recorded_at": {"type": "string", "format": "date-time"},
    }
    event = object_schema("Signed task state transition event", list(event_fields), event_fields)
    event["allOf"] = [{
        "if": {"properties": {"trigger": {"enum": REVIEW_TRIGGERS}},
               "required": ["trigger"]},
        "then": {"properties": {
            "executor_id": {"type": "string", "minLength": 1},
            "executor_principal_id": {"type": "string", "minLength": 1}}},
    }]
    return {"task.schema.json": task, "artifact.schema.json": artifact,
            "dependency_edge.schema.json": edge, "lock_record.schema.json": lock,
            "supersession_record.schema.json": supersession, "review_record.schema.json": review,
            "task_state_transition_event.schema.json": event}


def generate() -> None:
    for name, schema in schemas().items():
        write_json(SCHEMAS / name, schema)
    roles_policy = {
        "schema_version": "1.0.0", "authority_task": "P0-SG5-MS1", "status": "AWAITING_REVIEW",
        "identity_assurance": {"algorithm": "Ed25519", "missing_identity": "REJECT",
            "revoked_key": "REJECT", "separation_key": "principal_id"},
        "roles": {role: {"authoritative": True} for role in ROLES},
        "bootstrap": {"rc_authority": "person:27fan", "executor": "service:codex",
                      "audit_system": "system:audit"},
        "self_approval": {"prohibited": True,
            "rule": "No approving principal_id may equal the executor principal_id."},
        "risk_paths": {
            "STANDARD": {"reviews": ["AUTOMATED_VALIDATOR"]},
            "ELEVATED": {"reviews": ["TECHNICAL_STATISTICAL_REVIEWER"]},
            "GATE_CRITICAL": {"reviews": ["TECHNICAL_STATISTICAL_REVIEWER",
                "GOVERNANCE_SECURITY_REVIEWER"], "approval": ["RC_AUTHORITY"]}},
    }
    invalidation_policy = {
        "schema_version": "1.0.0", "authority_task": "P0-SG3-MS5", "default": "MATERIAL",
        "material_change": {"propagate_transitively": True, "affected_passed_tasks": "STALE",
                            "affected_unexecuted_tasks": "NOT_READY"},
        "nonmaterial_change": {"propagate": False, "signed_assessment_required": True},
        "unrelated_branches": "UNCHANGED", "cycle_policy": "REJECT_EDGE",
    }
    lock_policy = {
        "schema_version": "1.0.0", "authority_task": "P0-SG5-MS3",
        "lock_requires": ["schema_valid", "checksum_current", "provenance_complete",
                          "independent_signed_review", "git_commit", "RC_AUTHORITY"],
        "locked_edit": "TAMPER_REJECT", "replacement": "NEW_VERSION_ONLY",
        "supersession": {"replacement_must_be_locked": True,
                          "predecessor_retained": True, "propagate_staleness": True},
    }
    write_yaml(POLICIES / "roles_authority.yaml", roles_policy)
    write_yaml(POLICIES / "invalidation_policy.yaml", invalidation_policy)
    write_yaml(POLICIES / "versioned_lock_supersession.yaml", lock_policy)
    generate_supporting_artifacts(roles_policy)


def generate_supporting_artifacts(roles_policy: dict[str, Any]) -> None:
    task_template = {
        "task_id": "P0-SGX-MSX", "title": "Replace with executable task title", "phase": "P0",
        "step_group": "SGX", "scientific_purpose": "Explain why this task is scientifically necessary.",
        "depends_on": [], "consumes": [], "produces": [], "invalidates": [],
        "input_selector": {}, "preconditions": ["task_schema_valid"],
        "operation": {"type": "DOCUMENTATION", "description": "Declared deterministic operation"},
        "acceptance_criteria": ["Declared outputs validate and required review passes"],
        "blocking_conditions": [], "allowed_flags": [], "risk_class": "GATE_CRITICAL",
        "executor_role": "EXECUTOR",
        "reviewer_role": ["TECHNICAL_STATISTICAL_REVIEWER"],
        "approval_role": ["RC_AUTHORITY"],
        "retry_policy": {"maximum_attempts": 1, "retryable_errors": []},
        "checkpoint_policy": {"enabled": False, "boundaries": []},
        "idempotency_key": "P0-SGX-MSX-v1", "resource_limits": {},
        "security_classification": "INTERNAL", "status": "DRAFT", "artifact_version": "1.0.0",
    }
    artifact_template = {
        "artifact_id": "P0-SGX-MSX-A1", "artifact_type": "document", "schema_version": "1.0.0",
        "producer_task": "P0-SGX-MSX", "consumer_tasks": [], "path": "relative/path.ext",
        "format": "markdown", "schema_ref": None, "required_fields": [],
        "source_artifact_hashes": {}, "content_checksum": "0" * 64,
        "provenance_record": {"producer": "P0-SGX-MSX", "method": "declared operation"},
        "validation_procedure": {"type": "sha256_and_contract"},
        "retention_rule": "retain_all_gate_critical_versions",
        "sensitivity_classification": "INTERNAL", "version": "1.0.0", "status": "DRAFT",
    }
    reviewer_template = {
        "assignment_id": "REVIEW-ASSIGNMENT-ID", "subject_id": "P0-SGX-MSX",
        "subject_version": "1.0.0", "required_role": "TECHNICAL_STATISTICAL_REVIEWER",
        "actor_id": "registered-actor-id", "principal_id": "distinct-from-executor",
        "key_id": "active-ed25519-key", "conflict_check": "PASS", "status": "ASSIGNED",
    }
    write_yaml(TEMPLATES / "task.template.yaml", task_template)
    write_yaml(TEMPLATES / "artifact.template.yaml", artifact_template)
    write_yaml(TEMPLATES / "reviewer_assignment.template.yaml", reviewer_template)
    valid_task = dict(task_template)
    valid_task.update({"task_id": "SYN-TASK-001", "title": "Synthetic validation task",
                       "step_group": "SYN", "status": "READY", "artifact_version": "1.0.0"})
    invalid_tasks = [
        {"case_id": "TASK-INVALID-001", "expected_code": "required", "document": {"task_id": "X"}},
        {"case_id": "TASK-INVALID-002", "expected_code": "status_enum",
         "document": {**valid_task, "status": "DONE"}},
        {"case_id": "TASK-INVALID-003", "expected_code": "unknown_field",
         "document": {**valid_task, "caller_asserted_pass": True}},
    ]
    valid_artifact = dict(artifact_template)
    valid_artifact.update({"artifact_id": "SYN-ART-001", "producer_task": "SYN-TASK-001",
                           "path": "synthetic/output.json", "content_checksum": "a" * 64})
    invalid_artifacts = [
        {"case_id": "ART-INVALID-001", "expected_code": "checksum_pattern",
         "document": {**valid_artifact, "content_checksum": "not-a-hash"}},
        {"case_id": "ART-INVALID-002", "expected_code": "status_enum",
         "document": {**valid_artifact, "status": "CURRENT"}},
        {"case_id": "ART-INVALID-003", "expected_code": "provenance_required",
         "document": {**valid_artifact, "provenance_record": {}}},
    ]
    write_yaml(FIXTURES / "valid_task_examples.yaml", [valid_task])
    write_yaml(FIXTURES / "invalid_task_examples.yaml", invalid_tasks)
    write_yaml(FIXTURES / "valid_artifact_examples.yaml", [valid_artifact])
    write_yaml(FIXTURES / "invalid_artifact_examples.yaml", invalid_artifacts)
    staleness_cases = [
        {"case_id": "STALE-001", "description": "Direct consumer becomes stale",
         "materiality": "MATERIAL", "expected_affected": ["TASK:SYN-TASK-B"]},
        {"case_id": "STALE-002", "description": "Transitive descendant becomes stale",
         "materiality": "MATERIAL", "expected_affected": ["TASK:SYN-TASK-B", "TASK:SYN-TASK-C"]},
        {"case_id": "STALE-003", "description": "Unrelated branch remains current",
         "materiality": "MATERIAL", "expected_unaffected": ["TASK:SYN-TASK-X"]},
        {"case_id": "STALE-004", "description": "Signed nonmaterial edge does not propagate",
         "materiality": "NONMATERIAL", "expected_affected": []},
        {"case_id": "STALE-005", "description": "Cycle-forming edge is rejected",
         "expected_reason": "CYCLE_DETECTED"},
    ]
    lock_cases = [
        {"case_id": "LOCK-001", "description": "Validated committed reviewed artifact locks",
         "expected": "ALLOWED"},
        {"case_id": "LOCK-002", "description": "Post-lock byte edit is tampering",
         "expected_reason": "LOCKED_ARTIFACT_TAMPERED"},
        {"case_id": "LOCK-003", "description": "Same-principal producer cannot lock",
         "expected_reason": "SELF_APPROVAL_PROHIBITED"},
        {"case_id": "LOCK-004", "description": "Replacement must be locked before supersession",
         "expected_reason": "REPLACEMENT_NOT_LOCKED"},
        {"case_id": "LOCK-005", "description": "Supersession retains predecessor and stales descendants",
         "expected": "ALLOWED"},
    ]
    write_yaml(VECTORS / "staleness_propagation_cases.yaml", staleness_cases)
    write_yaml(VECTORS / "lock_supersession_cases.yaml", lock_cases)
    write_text(SG3 / "task_contract.md", """
# Task contract

`task.schema.json` is the authority for executable task definitions. Unknown fields fail closed.
Identity, roles, dependencies, artifacts, facts, and reviews are resolved from the SQLite authority;
transition callers cannot assert them. Every mutation is signed, idempotent, revision-checked, and audited.

The `status` field uses the thirteen-state vocabulary. Exit status alone never satisfies acceptance.
Gate-critical passage requires the declared independent review roles and RC authorization.
""")
    write_text(SG3 / "artifact_contract.md", """
# Artifact contract

An artifact is a versioned record tied to actual bytes, SHA-256, producer task, consumers, source hashes,
provenance, validation, retention, and sensitivity. Registration recomputes the checksum. Validation
rechecks bytes and every current source. Locked versions must be committed to Git and cannot be edited.
An edit is a new draft version; the old version stays authoritative until atomic supersession.
""")
    write_text(SG3 / "dependency_invalidation_model.md", """
# Dependency, invalidation, and staleness model

Edges are explicit task-to-task, artifact-to-task, or artifact-to-artifact relationships. Cycle-forming
edges are rejected. A material upstream replacement traverses only reachable descendants: previously
accepted tasks become `STALE`, unexecuted affected tasks become `NOT_READY`, and unrelated branches
remain unchanged. A nonmaterial edge never propagates without a signed materiality assessment.
""")
    write_text(SG5 / "roles_authority.md", """
# Roles and authority

Identity is an Ed25519 key bound to an actor and a stable `principal_id`. Authorization is derived from
active registry assignments. Missing, invalid, unknown, expired, suspended, or revoked identities fail
closed. Approval independence compares principals rather than role labels or keys, so issuing a second
key cannot bypass self-approval rules. `person:27fan` bootstraps RC authority; `service:codex` executes;
`system:audit` validates and orchestrates. If 27fan authors an artifact, another principal must approve it.
""")
    write_text(SG5 / "versioned_lock_supersession.md", """
# Versioned locking and supersession

Locking requires current bytes, schema validity, source currency, provenance, an independent signed review,
a clean Git commit, and RC authority. A locked checksum mismatch is tampering. Corrections create a new
version. Only after that replacement is independently reviewed and locked may one atomic operation mark
the predecessor `SUPERSEDED`, select the replacement as current, and invalidate material descendants.
""")
    base_report = {"schema_version": "1.0.0", "automated_validation_status": "NOT_RUN",
                   "independent_review_status": "PENDING", "overall_task_state": "RUNNING",
                   "failures": [], "warnings": ["Generated contracts require executable validation."]}
    for name, task in (("task_schema_validation.json", "P0-SG3-MS3"),
                       ("artifact_schema_validation.json", "P0-SG3-MS4"),
                       ("dependency_rule_validation.json", "P0-SG3-MS5"),
                       ("roles_authority_validation.json", "P0-SG5-MS1"),
                       ("lock_supersession_validation.json", "P0-SG5-MS3")):
        write_json(REPORTS / name, {**base_report, "producer_task": task})
    review = {
        "review_id": "WAVE-A-MS1-UNBIASED-REVIEW-20260722", "verdict": "CORRECTION_REQUIRED",
        "reviewed_version": "2.0.0", "baseline_commit": "bb7684c",
        "findings": [
            {"severity": "HIGH", "code": "MISSING_IDENTITY_FAILS_OPEN"},
            {"severity": "HIGH", "code": "REAL_STALE_UPSTREAM_BLOCKS_INVALIDATION"},
            {"severity": "MEDIUM", "code": "CALLER_ASSERTED_EVIDENCE"},
            {"severity": "MEDIUM", "code": "NO_DURABLE_ATOMIC_AUTHORITY"},
            {"severity": "MEDIUM", "code": "SCHEMA_AND_VALIDATOR_SUPERFICIAL"}],
        "independent_review_status": "PENDING_SIGNED_REVIEW",
    }
    write_json(REPORTS / "task_state_unbiased_review.json", review)
    write_json(REPORTS / "p0_sg3_ms1_corrective_action_report.json", {
        "schema_version": "1.0.0", "task_id": "P0-SG3-MS1",
        "corrective_action_status": "IN_PROGRESS", "overall_verdict": "CORRECTION_REQUIRED",
        "blocking_findings": ["MISSING_IDENTITY_FAIL_OPEN",
            "INVALID_STALENESS_PROPAGATION_TEST", "EVENT_SCHEMA_NOT_EXECUTED"],
        "replacement_validation_report": "reports/task_state_validation_v2.json",
        "independent_rereview": "REQUIRED"})
    write_text(REVIEWS / "p0_sg3_ms1_independent_review_response.md", """
# P0-SG3-MS1 independent review response

The independent verdict on the v0.2 baseline is accepted as `CORRECTION_REQUIRED`. The prior internal
validation report is retained and marked invalidated. The corrected candidate adds fail-closed identity
reason codes, real stale/superseded invalidation evidence, permanent adversarial vectors, generated-event
Draft 2020-12 schema validation, durable SQLite authority, idempotency, and optimistic revision control.

This response is not an approval. P0-SG3-MS1, Wave A, and RC0 remain blocked until a different technical
and governance principal signs the re-review of the corrected candidate and its replacement report.
""")
    write_json(P0 / "migration_records" / "wave_a_v0.2_to_v0.3.json", {
        "migration_id": "WAVE-A-0.2-TO-0.3", "source_commit": "bb7684c",
        "source_tag": "wave-a-ms1-v0.2-prehardening", "source_status": "CORRECTION_REQUIRED",
        "replacement_version": "0.3.1", "supersession_status": "PENDING_REPLACEMENT_REVIEW",
        "reason": "Adversarial review found fail-open identity and invalidation behavior."})
    model_path = SG3 / "task_state_model.yaml"
    model = json.loads(model_path.read_text(encoding="utf-8"))
    model.update({"schema_version": "3.1.0", "version": "3.1.0", "status": "CORRECTION_REQUIRED",
                  "review_status": "PENDING_INDEPENDENT_TECHNICAL_REVIEW"})
    model["enforcement_scope"] = {
        "pure_evaluator": "REGISTRY_DERIVED_POLICY_EVALUATION",
        "public_service": "AUTHORITATIVE_TRANSACTIONAL_ENFORCEMENT",
        "authoritative_identity_verification": True,
        "authoritative_role_lookup": True,
        "artifact_existence_verification": True,
        "checksum_recalculation": True,
        "review_signature_verification": True,
        "dependency_registry_lookup": True,
        "caller_asserted_evidence_accepted": False,
    }
    model["reason_code_contract"] = REASON_CODES
    model["dependency_staleness_policy"]["valid_invalidation_evidence"] = [
        "STALE_UPSTREAM", "SUPERSEDED_UPSTREAM", "VALID_INVALIDATION_EVENT",
        "VALID_SUPERSESSION_RECORD", "UPSTREAM_VERSION_CHANGED", "UPSTREAM_CHECKSUM_CHANGED"]
    model["role_authority"] = {"status": "AUTHORITATIVE_AWAITING_REVIEW",
        "authoritative_task": "P0-SG5-MS1", "rule": "Registry roles and principal separation apply."}
    model["self_approval_policy"]["rule"] = (
        "actor principal_id must differ from executor principal_id for every approval decision.")
    for role in model["roles"]:
        role["provisional"] = False
    model["dependency_staleness_policy"]["detail_status"] = "AUTHORITATIVE_AWAITING_REVIEW"
    model_path.write_text(json.dumps(model, separators=(",", ":")) + "\n", encoding="utf-8")
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=[
        "from_state", "to_state", "trigger", "allowed_role", "required_conditions",
        "required_artifacts", "blocking_conditions", "transition_class", "test_case_id"])
    writer.writeheader()
    for transition in model["transitions"]:
        writer.writerow({"from_state": transition["from_state"], "to_state": transition["to_state"],
            "trigger": transition["trigger"], "allowed_role": "|".join(transition["allowed_roles"]),
            "required_conditions": "|".join(transition["required_conditions"]),
            "required_artifacts": "|".join(transition["required_artifacts"]),
            "blocking_conditions": "|".join(transition["blocking_conditions"]),
            "transition_class": transition["transition_class"],
            "test_case_id": transition["transition_id"]})
    (SG3 / "task_state_transition_table.csv").write_text(output.getvalue(), encoding="utf-8", newline="")
    state_rows = "\n".join(
        f"| `{state['name']}` | {state['description']} | {'yes' if state['executable'] else 'no'} | "
        f"{'yes' if state['reviewable'] else 'no'} |"
        for state in model["states"])
    write_text(SG3 / "task_state_model.md", f"""
# Task-state model v3.1.0

## Authority and completion state

This document explains `task_state_model.yaml`. The pure state-machine class evaluates only trusted,
registry-derived context; it does not accept public caller assertions. The transactional service verifies
signatures, roles, task state, artifacts, dependencies, reviews, and revision before invoking the evaluator.
The overall verdict remains `CORRECTION_REQUIRED` until signed independent technical/governance re-review.

## States

| State | Meaning | Executable | Reviewable |
|---|---|---:|---:|
{state_rows}

`DRAFT` means the task contract itself is incomplete. `NOT_READY` means the contract validates but a
prerequisite does not. `BLOCKED` is recoverable operational interruption, while `FAILED` is a blocking or
nonrecoverable failure. `STALE` means previously acceptable work is no longer current; it does not claim the
original execution was wrong. `SUPERSEDED` is immutable historical work replaced by an authoritative version.

## Normal and corrective lifecycles

```text
DRAFT -> NOT_READY -> READY -> RUNNING -> AWAITING_REVIEW -> PASSED
AWAITING_REVIEW -> CORRECTION_REQUIRED -> READY -> RUNNING -> AWAITING_REVIEW
PASSED -> STALE -> READY -> RUNNING -> AWAITING_REVIEW -> PASSED
PASSED v1 -> SUPERSEDED; independently reviewed and locked v2 becomes current
```

## Executable decision rule

A public request supplies only the requested state, trigger, acting signed identity, idempotency key,
expected revision, and evidence references. The service derives roles, stable principal, executor identity,
dependencies, current artifact bytes and checksums, facts, blockers, and signed reviews from SQLite. It then
evaluates the declared edge. Unknown edges, missing identity, stale execution inputs, caller-asserted evidence,
same-principal approval, revision conflicts, and incomplete event context fail closed with stable reason codes.

`PASSED -> STALE` and `PASSED_WITH_FLAGS -> STALE` require a genuinely stale/superseded upstream or a
verified invalidation, supersession, version-change, or checksum-change record. A merely `PASSED` upstream
without verified change evidence is rejected as `MISSING_INVALIDATION_EVIDENCE`. Dependency-currency blockers
continue to apply to readiness, execution, review passage, and rerun transitions.

## Identity separation

Roles are authoritative under P0-SG5-MS1. Ed25519 keys bind actors to `principal_id`. Review independence is
enforced by principal, not by role string, actor alias, or key ID. Therefore issuing another key or switching
roles cannot make an executor an independent reviewer of the same work.

## Audit and locking

Every allow and reject decision is transactionally appended to a signed hash chain. Gate-critical passage,
locking, and supersession also require current deterministic audit exports. Locked bytes must match their SHA-256
and Git commit; corrections create a new version and targeted supersession stales only material descendants.
""")
    legal_path = VECTORS / "legal_state_transitions.yaml"
    legal = json.loads(legal_path.read_text(encoding="utf-8"))
    legal.update({"schema_version": "3.1.0",
        "engine_contract": "src/control_plane/task_state_machine.py + src/control_plane/task_service.py"})
    for case in legal["cases"]:
        if case["case_id"] == "L025":
            case["dependency_states"] = {"P0-UPSTREAM-1": "STALE"}
        elif case["case_id"] == "L027":
            case["dependency_states"] = {"P0-UPSTREAM-1": "SUPERSEDED"}
    legal_path.write_text(json.dumps(legal, separators=(",", ":")) + "\n", encoding="utf-8")

    illegal_path = VECTORS / "illegal_state_transitions.yaml"
    illegal = json.loads(illegal_path.read_text(encoding="utf-8"))
    illegal.update({"schema_version": "3.1.0",
        "engine_contract": "src/control_plane/task_state_machine.py + src/control_plane/task_service.py"})
    for case in illegal["cases"]:
        if case["case_id"] == "I015":
            case["expected_reason_code"] = "UNAUTHORIZED_ROLE"
        elif case["case_id"] == "I020":
            case["event_record"] = {"event_id": "EVT-I020", "attempt_id": "ATTEMPT-I020",
                "task_version": "1.0.0", "input_artifact_versions": []}
            case["expected_reason_code"] = "MISSING_INVALIDATION_EVIDENCE"
    illegal_path.write_text(json.dumps(illegal, separators=(",", ":")) + "\n", encoding="utf-8")

    def adversarial_case(case_id: str, from_state: str, to_state: str, trigger: str,
                         role: str, expected: str, reason: str, **overrides: Any) -> dict[str, Any]:
        transition = next((item for item in model["transitions"]
            if item["from_state"] == from_state and item["to_state"] == to_state
            and item["trigger"] == trigger), None)
        case = {
            "case_id": case_id, "task_id": "P0-ADVERSARIAL-TASK",
            "current_state": from_state, "requested_state": to_state, "trigger": trigger,
            "actor_role": role, "actor_id": "reviewer-1",
            "actor_principal_id": "principal-reviewer", "executor_id": "executor-1",
            "executor_principal_id": "principal-executor",
            "conditions": list(transition["required_conditions"]) if transition else [],
            "available_artifacts": list(transition["required_artifacts"]) if transition else [],
            "review_events": list(transition["required_review_events"]) if transition else [],
            "dependency_states": {"P0-UPSTREAM-1": "PASSED"},
            "invalidation_evidence": [], "active_blocking_conditions": [],
            "event_record": {"event_id": f"EVT-{case_id}", "attempt_id": f"ATTEMPT-{case_id}",
                "task_version": "1.0.0", "input_artifact_versions": []},
            "expected_decision": expected, "expected_reason_code": reason,
        }
        case.update(overrides)
        return case

    adversarial = {"schema_version": "1.0.0", "producer_task": "P0-SG3-MS1",
        "purpose": "Permanent adversarial identity, invalidation, and reactivation regression suite.",
        "cases": [
            adversarial_case("ADV-ID-001", "AWAITING_REVIEW", "PASSED",
                "REQUIRED_REVIEWS_APPROVED", "TECHNICAL_STATISTICAL_REVIEWER",
                "REJECTED", "MISSING_ACTOR_ID", actor_id="", actor_principal_id=""),
            adversarial_case("ADV-ID-002", "AWAITING_REVIEW", "PASSED",
                "REQUIRED_REVIEWS_APPROVED", "TECHNICAL_STATISTICAL_REVIEWER",
                "REJECTED", "MISSING_EXECUTOR_ID", executor_id=None,
                executor_principal_id=None),
            adversarial_case("ADV-ID-003", "AWAITING_REVIEW", "PASSED",
                "REQUIRED_REVIEWS_APPROVED", "TECHNICAL_STATISTICAL_REVIEWER",
                "REJECTED", "SELF_APPROVAL_PROHIBITED", actor_id="executor-1",
                actor_principal_id="principal-executor"),
            adversarial_case("ADV-ID-004", "AWAITING_REVIEW", "PASSED",
                "REQUIRED_REVIEWS_APPROVED", "EXECUTOR", "REJECTED", "UNAUTHORIZED_ROLE"),
            adversarial_case("ADV-ID-005", "AWAITING_REVIEW", "PASSED",
                "REQUIRED_REVIEWS_APPROVED", "TECHNICAL_STATISTICAL_REVIEWER", "ALLOWED", "OK"),
            adversarial_case("ADV-ST-001", "PASSED", "STALE", "DEPENDENCY_INVALIDATED",
                "SYSTEM_ORCHESTRATOR", "ALLOWED", "OK",
                dependency_states={"P0-UPSTREAM-1": "STALE"}),
            adversarial_case("ADV-ST-002", "PASSED", "STALE", "DEPENDENCY_INVALIDATED",
                "SYSTEM_ORCHESTRATOR", "ALLOWED", "OK",
                dependency_states={"P0-UPSTREAM-1": "SUPERSEDED"}),
            adversarial_case("ADV-ST-003", "PASSED_WITH_FLAGS", "STALE", "DEPENDENCY_INVALIDATED",
                "SYSTEM_ORCHESTRATOR", "ALLOWED", "OK",
                dependency_states={"P0-UPSTREAM-1": "STALE"}),
            adversarial_case("ADV-ST-004", "PASSED", "STALE", "DEPENDENCY_INVALIDATED",
                "SYSTEM_ORCHESTRATOR", "REJECTED", "MISSING_INVALIDATION_EVIDENCE"),
            adversarial_case("ADV-ST-005", "READY", "RUNNING", "EXECUTION_STARTED",
                "EXECUTOR", "REJECTED", "STALE_DEPENDENCY",
                dependency_states={"P0-UPSTREAM-1": "STALE"}),
            adversarial_case("ADV-ST-006", "AWAITING_REVIEW", "PASSED",
                "REQUIRED_REVIEWS_APPROVED", "TECHNICAL_STATISTICAL_REVIEWER",
                "REJECTED", "STALE_DEPENDENCY",
                dependency_states={"P0-UPSTREAM-1": "STALE"}),
            adversarial_case("ADV-ST-007", "SUPERSEDED", "RUNNING", "EXECUTION_STARTED",
                "EXECUTOR", "REJECTED", "ILLEGAL_TRANSITION"),
            adversarial_case("ADV-ST-008", "STALE", "PASSED", "REQUIRED_REVIEWS_APPROVED",
                "TECHNICAL_STATISTICAL_REVIEWER", "REJECTED", "ILLEGAL_TRANSITION"),
        ]}
    write_yaml(VECTORS / "adversarial_state_transitions.yaml", adversarial)

    manifest_path = P0 / "phase_0_execution_manifest.yaml"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["status"] = "IN_PROGRESS"
    manifest["correction_cycle"] = "ACTIVE"
    manifest["wave_a"]["state"] = "CORRECTION_REQUIRED"
    manifest["rc0_status"] = "NOT_READY"
    for task in manifest["tasks"]:
        if task["task_id"] == "P0-SG3-MS1":
            task["state"] = "CORRECTION_REQUIRED"
            task["state_reason"] = (
                "Independent review remains CORRECTION_REQUIRED; corrected candidate awaits signed re-review.")
            for output_path in (
                "00_project_definition_and_architecture/tests/test_vectors/adversarial_state_transitions.yaml",
                "00_project_definition_and_architecture/reports/p0_sg3_ms1_corrective_action_report.json",
                "00_project_definition_and_architecture/reports/task_state_validation_v2.json",
                "00_project_definition_and_architecture/reviews/p0_sg3_ms1_independent_review_response.md",
                "tests/unit/test_transition_event_schema.py",
            ):
                if output_path not in task["expected_outputs"]:
                    task["expected_outputs"].append(output_path)
    manifest_path.write_text(json.dumps(manifest, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    generate()
