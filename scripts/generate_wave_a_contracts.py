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
SG3 = P0 / "02_execution_contract" / "sg3_state_task_artifact_dependency"
SG5 = P0 / "03_governance" / "sg5_review_lock_change_recovery"

STATES = ["DRAFT", "NOT_READY", "READY", "RUNNING", "BLOCKED", "AWAITING_REVIEW",
          "CORRECTION_REQUIRED", "PASSED", "PASSED_WITH_FLAGS", "FAILED", "STALE",
          "SUPERSEDED", "CANCELLED"]
ROLES = ["EXECUTOR", "AUTOMATED_VALIDATOR", "SCIENTIFIC_REVIEWER",
         "TECHNICAL_STATISTICAL_REVIEWER", "GOVERNANCE_SECURITY_REVIEWER",
         "RC_AUTHORITY", "SYSTEM_ORCHESTRATOR"]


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
        "event_id": {"type": "string", "minLength": 1}, "task_id": {"type": "string"},
        "transition_id": {"type": ["string", "null"]}, "from_state": {"enum": STATES},
        "to_state": {"enum": STATES}, "trigger": {"type": "string"},
        "actor": {"type": "object", "additionalProperties": False,
            "required": ["id", "principal_id", "key_id", "roles", "signature"],
            "properties": {"id": {"type": "string", "minLength": 1},
                "principal_id": {"type": "string", "minLength": 1},
                "key_id": {"type": "string", "minLength": 1},
                "roles": role_list, "signature": {"type": "string", "minLength": 20}}},
        "executor_id": {"type": ["string", "null"]},
        "executor_principal_id": {"type": ["string", "null"]},
        "task_version": {"type": "string"}, "attempt_id": {"type": "string"},
        "input_artifact_versions": {"type": "array"},
        "decision": {"enum": ["ALLOWED", "REJECTED"]}, "reason_code": {"type": "string"},
        "idempotency_key": {"type": "string", "minLength": 1},
        "request_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
        "recorded_at": {"type": "string", "format": "date-time"},
    }
    event = object_schema("Signed task state transition event", list(event_fields), event_fields)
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
    write_json(P0 / "migration_records" / "wave_a_v0.2_to_v0.3.json", {
        "migration_id": "WAVE-A-0.2-TO-0.3", "source_commit": "bb7684c",
        "source_tag": "wave-a-ms1-v0.2-prehardening", "source_status": "CORRECTION_REQUIRED",
        "replacement_version": "0.3.0", "supersession_status": "PENDING_REPLACEMENT_REVIEW",
        "reason": "Adversarial review found fail-open identity and invalidation behavior."})
    model_path = SG3 / "task_state_model.yaml"
    model = json.loads(model_path.read_text(encoding="utf-8"))
    model.update({"schema_version": "3.0.0", "version": "3.0.0", "status": "CORRECTION_REQUIRED",
                  "review_status": "PENDING_INDEPENDENT_TECHNICAL_REVIEW"})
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
# Task-state model v3.0.0

## Authority and completion state

This document explains `task_state_model.yaml`; the YAML model and transactional service are executable
authority. All thirteen states and thirty-four declared transitions validate automatically. The implementation
remains `AWAITING_REVIEW`: automated PASS cannot replace signed independent technical/governance review.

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

`PASSED -> STALE` is an invalidation transition, so a genuinely stale or superseded upstream dependency is
evidence for that transition rather than a blocker. Dependency-currency blockers continue to apply to readiness,
execution, review passage, and rerun transitions.

## Identity separation

Roles are authoritative under P0-SG5-MS1. Ed25519 keys bind actors to `principal_id`. Review independence is
enforced by principal, not by role string, actor alias, or key ID. Therefore issuing another key or switching
roles cannot make an executor an independent reviewer of the same work.

## Audit and locking

Every allow and reject decision is transactionally appended to a signed hash chain. Gate-critical passage,
locking, and supersession also require current deterministic audit exports. Locked bytes must match their SHA-256
and Git commit; corrections create a new version and targeted supersession stales only material descendants.
""")
    for vector_name in ("legal_state_transitions.yaml", "illegal_state_transitions.yaml"):
        vector_path = VECTORS / vector_name
        vector = json.loads(vector_path.read_text(encoding="utf-8"))
        vector["schema_version"] = "3.0.0"
        vector["engine_contract"] = "src/control_plane/task_state_machine.py + src/control_plane/task_service.py"
        vector_path.write_text(json.dumps(vector, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    generate()
