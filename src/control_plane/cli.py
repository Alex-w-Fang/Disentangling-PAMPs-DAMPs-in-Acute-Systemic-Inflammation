"""`workflow` command surface for Wave A control-plane operations."""

from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path
from typing import Any

from .authority import SignedRequest
from .errors import Decision
from .service import ControlPlane
from .validation import load_document


DEFAULT_KEYS = {
    "person:27fan": "user-27fan-ed25519-v1",
    "service:codex": "codex-executor-ed25519-v1",
    "system:audit": "audit-system-ed25519-v1",
}


def _emit(value: Any) -> int:
    if isinstance(value, Decision):
        payload, code = value.to_dict(), (0 if value.allowed else 2)
    else:
        payload, code = value, 0
    print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))
    return code


def _signed(control: ControlPlane, args: argparse.Namespace, payload: dict[str, Any]) -> SignedRequest:
    actor = args.actor
    key_id = args.key_id or DEFAULT_KEYS.get(actor)
    if not key_id:
        raise ValueError("--key-id is required for an unrecognized actor")
    idempotency = args.idempotency_key or f"CLI-{uuid.uuid4()}"
    return control.sign_request(actor, key_id, idempotency, payload)


def _add_signer(parser: argparse.ArgumentParser, default_actor: str) -> None:
    parser.add_argument("--actor", default=default_actor)
    parser.add_argument("--key-id")
    parser.add_argument("--idempotency-key")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="workflow", description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--database", type=Path)
    parser.add_argument("--key-store", type=Path)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init")
    status = sub.add_parser("status")
    status.add_argument("--task-id")
    sub.add_parser("ready")
    sub.add_parser("graph")
    sub.add_parser("artifacts")
    explain = sub.add_parser("explain-block")
    explain.add_argument("task_id")

    task_register = sub.add_parser("task-register")
    task_register.add_argument("file", type=Path)
    _add_signer(task_register, "service:codex")
    transition = sub.add_parser("transition")
    transition.add_argument("task_id")
    transition.add_argument("requested_state")
    transition.add_argument("trigger")
    transition.add_argument("--expected-revision", type=int, required=True)
    transition.add_argument("--expected-state", required=True)
    _add_signer(transition, "service:codex")
    fact = sub.add_parser("fact-record")
    fact.add_argument("task_id")
    fact.add_argument("fact_name")
    fact.add_argument("--value", choices=("true", "false"), default="true")
    _add_signer(fact, "system:audit")
    review = sub.add_parser("review")
    review.add_argument("subject_kind", choices=("TASK", "ARTIFACT", "WAVE"))
    review.add_argument("subject_id")
    review.add_argument("event_type")
    review.add_argument("verdict", choices=(
        "APPROVED", "APPROVED_WITH_FLAGS", "CORRECTION_REQUIRED", "REJECTED"))
    review.add_argument("role_name")
    review.add_argument("--subject-version")
    review.add_argument("--rationale", required=True)
    _add_signer(review, "person:27fan")

    artifact_register = sub.add_parser("artifact-register")
    artifact_register.add_argument("file", type=Path)
    _add_signer(artifact_register, "service:codex")
    artifact_validate = sub.add_parser("artifact-validate")
    artifact_validate.add_argument("artifact_id")
    artifact_validate.add_argument("version")
    _add_signer(artifact_validate, "system:audit")
    revise = sub.add_parser("artifact-revise")
    revise.add_argument("artifact_id")
    revise.add_argument("from_version")
    revise.add_argument("new_version")
    revise.add_argument("new_path")
    revise.add_argument("--reason", required=True)
    _add_signer(revise, "service:codex")
    dependency = sub.add_parser("dependency-add")
    dependency.add_argument("file", type=Path)
    _add_signer(dependency, "service:codex")
    lock = sub.add_parser("lock")
    lock.add_argument("artifact_id")
    lock.add_argument("version")
    lock.add_argument("--rationale", required=True)
    _add_signer(lock, "person:27fan")
    supersede = sub.add_parser("supersede")
    supersede.add_argument("artifact_id")
    supersede.add_argument("old_version")
    supersede.add_argument("new_version")
    supersede.add_argument("--rationale", required=True)
    _add_signer(supersede, "person:27fan")
    invalidate = sub.add_parser("invalidate")
    invalidate.add_argument("--from", dest="artifact_id", required=True)
    invalidate.add_argument("--cause", required=True)
    _add_signer(invalidate, "system:audit")

    sub.add_parser("audit-export")
    sub.add_parser("audit-verify")
    rebuild = sub.add_parser("audit-rebuild")
    rebuild.add_argument("snapshot", type=Path)
    rebuild.add_argument("target_database", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    control = ControlPlane(
        args.root, database_path=args.database, key_store_path=args.key_store)
    try:
        if args.command == "init":
            return _emit(control.bootstrap())
        if args.command == "status":
            return _emit(control.status(args.task_id))
        if args.command == "ready":
            return _emit(control.ready())
        if args.command == "graph":
            return _emit(control.graph())
        if args.command == "artifacts":
            return _emit(control.artifacts())
        if args.command == "explain-block":
            return _emit(control.explain_block(args.task_id))
        if args.command == "task-register":
            return _emit(control.register_task(_signed(
                control, args, {"operation": "REGISTER_TASK", "task": load_document(args.file)})))
        if args.command == "transition":
            return _emit(control.transition(_signed(control, args, {
                "operation": "TRANSITION_TASK", "task_id": args.task_id,
                "requested_state": args.requested_state, "trigger": args.trigger,
                "expected_state": args.expected_state,
                "expected_revision": args.expected_revision})))
        if args.command == "fact-record":
            return _emit(control.record_fact(_signed(control, args, {
                "operation": "RECORD_FACT", "task_id": args.task_id,
                "fact_name": args.fact_name, "value": args.value == "true"})))
        if args.command == "review":
            return _emit(control.record_review(_signed(control, args, {
                "operation": "RECORD_REVIEW", "subject_kind": args.subject_kind,
                "subject_id": args.subject_id, "subject_version": args.subject_version,
                "event_type": args.event_type, "verdict": args.verdict,
                "role_name": args.role_name, "rationale": args.rationale})))
        if args.command == "artifact-register":
            return _emit(control.register_artifact(_signed(
                control, args, {"operation": "REGISTER_ARTIFACT",
                                "artifact": load_document(args.file)})))
        if args.command == "artifact-validate":
            return _emit(control.validate_artifact(_signed(control, args, {
                "operation": "VALIDATE_ARTIFACT", "artifact_id": args.artifact_id,
                "version": args.version})))
        if args.command == "artifact-revise":
            return _emit(control.revise_artifact(_signed(control, args, {
                "operation": "REVISE_ARTIFACT", "artifact_id": args.artifact_id,
                "from_version": args.from_version, "new_version": args.new_version,
                "new_path": args.new_path, "reason": args.reason})))
        if args.command == "dependency-add":
            return _emit(control.add_dependency(_signed(
                control, args, {"operation": "ADD_DEPENDENCY", "edge": load_document(args.file)})))
        if args.command == "lock":
            return _emit(control.lock_artifact(_signed(control, args, {
                "operation": "LOCK_ARTIFACT", "artifact_id": args.artifact_id,
                "version": args.version, "rationale": args.rationale})))
        if args.command == "supersede":
            return _emit(control.supersede_artifact(_signed(control, args, {
                "operation": "SUPERSEDE_ARTIFACT", "artifact_id": args.artifact_id,
                "old_version": args.old_version, "new_version": args.new_version,
                "rationale": args.rationale})))
        if args.command == "invalidate":
            return _emit(control.invalidate(_signed(control, args, {
                "operation": "INVALIDATE", "artifact_id": args.artifact_id,
                "cause": args.cause})))
        if args.command == "audit-export":
            return _emit(control.export_audit())
        if args.command == "audit-verify":
            result = control.verify_audit()
            _emit(result)
            return 0 if result["validation_status"] == "PASS" else 2
        if args.command == "audit-rebuild":
            return _emit(control.rebuild_database(args.snapshot, args.target_database))
    except Exception as exc:
        return _emit({"decision": "REJECTED", "reason_code": type(exc).__name__,
                      "message": str(exc)}) or 2
    parser.error("Unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
