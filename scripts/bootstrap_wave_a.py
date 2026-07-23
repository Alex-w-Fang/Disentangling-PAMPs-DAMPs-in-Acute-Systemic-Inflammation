"""Bootstrap the live v0.3 authority from the preserved Phase 0 manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from control_plane.errors import canonical_json, sha256_file, sha256_text, utcnow
from control_plane.service import ControlPlane

P0 = ROOT / "00_project_definition_and_architecture"
WAVE_A = {"P0-SG3-MS1", "P0-SG3-MS3", "P0-SG3-MS4", "P0-SG3-MS5",
          "P0-SG5-MS1", "P0-SG5-MS3"}
EXTRA_OUTPUTS = {
    "P0-SG3-MS1": ["pyproject.toml", "src/control_plane/__init__.py",
        "src/control_plane/errors.py", "src/control_plane/signing.py",
        "src/control_plane/database.py", "src/control_plane/authority.py",
        "src/control_plane/task_state_machine.py", "src/control_plane/task_service.py",
        "src/control_plane/artifact_service.py", "src/control_plane/audit_service.py",
        "src/control_plane/service.py", "src/control_plane/cli.py",
        "src/control_plane/validation.py", "tests/integration/test_control_plane.py",
        "scripts/validate_wave_a.py", "scripts/bootstrap_wave_a.py",
        "scripts/refresh_wave_a_artifact_index.py",
        "00_project_definition_and_architecture/cli_command_reference.md"],
}


def risk(value: str) -> str:
    lowered = value.lower()
    if "gate-critical" in lowered:
        return "GATE_CRITICAL"
    if "elevated" in lowered:
        return "ELEVATED"
    return "STANDARD"


def reviewer_roles(value: str) -> list[str]:
    lowered, roles = value.lower(), []
    if "scientific" in lowered or "clinical" in lowered:
        roles.append("SCIENTIFIC_REVIEWER")
    if "technical" in lowered or "statistical" in lowered:
        roles.append("TECHNICAL_STATISTICAL_REVIEWER")
    if any(word in lowered for word in ("governance", "security", "privacy")):
        roles.append("GOVERNANCE_SECURITY_REVIEWER")
    return roles or ["TECHNICAL_STATISTICAL_REVIEWER"]


def task_contract(entry: dict[str, Any]) -> dict[str, Any]:
    risk_class = risk(entry["risk_class"])
    return {
        "task_id": entry["task_id"], "title": entry["title"], "phase": "P0",
        "step_group": entry["task_id"].split("-")[1],
        "scientific_purpose": f"Govern the declared Phase 0 work: {entry['title']}.",
        "depends_on": entry.get("dependencies", []), "consumes": [],
        "produces": entry.get("expected_outputs", []), "invalidates": [],
        "input_selector": {}, "preconditions": (["dependencies_satisfied"]
            if entry.get("dependencies") else ["task_schema_valid"]),
        "operation": {"type": "PHASE_0_CONTROLLED_WORK", "description": entry["title"]},
        "acceptance_criteria": ["Declared outputs validate and required independent review passes"],
        "blocking_conditions": ["stale_dependency", "missing_required_input"],
        "allowed_flags": [], "risk_class": risk_class, "executor_role": "EXECUTOR",
        "reviewer_role": reviewer_roles(entry.get("reviewer_role", "technical reviewer")),
        "approval_role": (["RC_AUTHORITY"] if risk_class == "GATE_CRITICAL" else []),
        "retry_policy": {"maximum_attempts": 1, "retryable_errors": []},
        "checkpoint_policy": {"enabled": False, "boundaries": []},
        "idempotency_key": f"{entry['task_id']}-contract-0.3.1", "resource_limits": {},
        "security_classification": "INTERNAL", "status": entry["state"],
        "artifact_version": "0.3.1",
    }


def signed(control: ControlPlane, actor: str, key: str, token: str, payload: dict[str, Any]):
    return control.sign_request(actor, key, token, payload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    p0 = root / "00_project_definition_and_architecture"
    control = ControlPlane(root)
    bootstrap = control.bootstrap()
    manifest = json.loads((p0 / "phase_0_execution_manifest.yaml").read_text(encoding="utf-8"))
    task_results = []
    for entry in manifest["tasks"]:
        request = signed(control, "service:codex", "codex-executor-ed25519-v1",
            f"BOOTSTRAP-TASK-{entry['task_id']}-0.3.1",
            {"operation": "REGISTER_TASK", "task": task_contract(entry)})
        result = control.register_task(request)
        task_results.append(result.to_dict())
        if not result.allowed:
            raise RuntimeError(f"Task bootstrap failed: {entry['task_id']} {result.to_dict()}")
    edge_results = []
    for entry in manifest["tasks"]:
        for upstream in entry.get("dependencies", []):
            edge_id = f"EDGE-{upstream}-TO-{entry['task_id']}"
            edge = {"edge_id": edge_id, "source_kind": "TASK", "source_id": upstream,
                "source_version": None, "target_kind": "TASK", "target_id": entry["task_id"],
                "target_version": None, "edge_type": "TASK_DEPENDS_ON_TASK",
                "materiality": "MATERIAL"}
            result = control.add_dependency(signed(
                control, "service:codex", "codex-executor-ed25519-v1",
                f"BOOTSTRAP-{edge_id}-0.3.1", {"operation": "ADD_DEPENDENCY", "edge": edge}))
            edge_results.append(result.to_dict())
            if not result.allowed:
                raise RuntimeError(f"Edge bootstrap failed: {edge_id} {result.to_dict()}")
    outputs: list[tuple[str, str]] = []
    for entry in manifest["tasks"]:
        if entry["task_id"] not in WAVE_A:
            continue
        for path in entry.get("expected_outputs", []) + EXTRA_OUTPUTS.get(entry["task_id"], []):
            if (root / path).is_file():
                outputs.append((entry["task_id"], path))
    outputs = list(dict.fromkeys(outputs))
    artifact_results = []
    for index, (producer, relative_path) in enumerate(outputs, start=1):
        path = root / relative_path
        artifact_id = f"{producer}-A{index:03d}"
        contract = {
            "artifact_id": artifact_id, "artifact_type": path.stem.lower(),
            "schema_version": "1.0.0", "producer_task": producer, "consumer_tasks": [],
            "path": Path(relative_path).as_posix(), "format": path.suffix.lstrip(".") or "text",
            "schema_ref": None, "required_fields": [], "source_artifact_hashes": {},
            "content_checksum": sha256_file(str(path)),
            "provenance_record": {"producer_task": producer, "migration": "0.2-to-0.3"},
            "validation_procedure": {"type": "sha256_and_contract"},
            "retention_rule": "retain_all_gate_critical_versions",
            "sensitivity_classification": "INTERNAL", "version": "0.3.1", "status": "DRAFT"}
        registered = control.register_artifact(signed(
            control, "service:codex", "codex-executor-ed25519-v1",
            f"BOOTSTRAP-ARTIFACT-{artifact_id}",
            {"operation": "REGISTER_ARTIFACT", "artifact": contract}))
        if not registered.allowed:
            raise RuntimeError(f"Artifact registration failed: {artifact_id} {registered.to_dict()}")
        validated = control.validate_artifact(signed(
            control, "system:audit", "audit-system-ed25519-v1",
            f"BOOTSTRAP-VALIDATE-{artifact_id}",
            {"operation": "VALIDATE_ARTIFACT", "artifact_id": artifact_id, "version": "0.3.1"}))
        if not validated.allowed:
            raise RuntimeError(f"Artifact validation failed: {artifact_id} {validated.to_dict()}")
        artifact_results.append({"artifact_id": artifact_id, "path": relative_path,
                                 "registration": registered.to_dict(),
                                 "validation": validated.to_dict()})
    baseline_index = json.loads((p0 / "phase_0_artifact_index.yaml").read_text(encoding="utf-8"))
    baseline_hashes = {item["path"]: item["content_checksum"]
                       for item in baseline_index["artifacts"]}
    with control.database.transaction() as connection:
        if not connection.execute(
            "SELECT 1 FROM migration_records WHERE migration_id='WAVE-A-0.2-TO-0.3'"
        ).fetchone():
            event_id, _ = control.database.append_event(
                connection, event_type="PROTOTYPE_MIGRATION_RECORDED", decision="ALLOWED",
                reason_code="OK", actor_id="system:audit", key_id="audit-system-ed25519-v1",
                object_kind="WAVE", object_id="WAVE_A",
                idempotency_key=None,
                request_hash=sha256_text(canonical_json(baseline_hashes)),
                payload={"source_commit": "bb7684c", "source_tag": "wave-a-ms1-v0.2-prehardening",
                         "source_artifact_count": len(baseline_hashes)}, request_signature=None,
                audit_key_id="audit-system-ed25519-v1", audit_signer=control.authority.audit_signer)
            connection.execute(
                """INSERT INTO migration_records(
                    migration_id,description,source_commit,source_hashes_json,status,created_at
                ) VALUES(?,?,?,?,?,?)""",
                ("WAVE-A-0.2-TO-0.3", "Preserve correction-required v0.2 and stage v0.3 replacement",
                 "bb7684c", canonical_json(baseline_hashes), "AWAITING_REVIEW", utcnow()))
    report = {
        "schema_version": "1.0.0", "bootstrap_status": "PASS",
        "database": str(control.database_path), "bootstrap": bootstrap,
        "registered_task_count": len(task_results), "registered_edge_count": len(edge_results),
        "registered_validated_artifact_count": len(artifact_results),
        "source_commit": "bb7684c", "source_tag": "wave-a-ms1-v0.2-prehardening",
        "wave_a_state": "CORRECTION_REQUIRED",
        "corrected_candidate_state": "AWAITING_INDEPENDENT_REREVIEW",
        "independent_review_status": "CORRECTION_REQUIRED_PENDING_REREVIEW",
        "generated_at": utcnow(), "real_biological_evidence_processed": False,
    }
    report_path = p0 / "reports" / "wave_a_bootstrap_report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    export = control.export_audit()
    verification = control.verify_audit()
    if verification["validation_status"] != "PASS":
        raise RuntimeError(f"Audit verification failed: {verification}")
    print(json.dumps({**report, "audit_export": export,
                      "audit_verification": verification["validation_status"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
