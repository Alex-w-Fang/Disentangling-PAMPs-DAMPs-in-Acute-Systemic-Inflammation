# Task-state model v3.1.0

## Authority and completion state

This document explains `task_state_model.yaml`. The pure state-machine class evaluates only trusted,
registry-derived context; it does not accept public caller assertions. The transactional service verifies
signatures, roles, task state, artifacts, dependencies, reviews, and revision before invoking the evaluator.
The overall verdict remains `CORRECTION_REQUIRED` until signed independent technical/governance re-review.

## States

| State | Meaning | Executable | Reviewable |
|---|---|---:|---:|
| `DRAFT` | Task definition is incomplete and cannot execute. | no | no |
| `NOT_READY` | Task contract is valid but prerequisites are incomplete. | no | no |
| `READY` | Task definition and preconditions validate; an authorized executor may claim it. | yes | no |
| `RUNNING` | An authorized executor owns an active recorded attempt. | yes | no |
| `BLOCKED` | A recoverable operational problem prevents progress; scientific failure does not belong here. | no | no |
| `AWAITING_REVIEW` | Outputs, schemas, checksums, provenance, and automated checks permit formal review. | no | yes |
| `CORRECTION_REQUIRED` | A reviewer identified a remediable defect; the task is not accepted. | no | yes |
| `PASSED` | All blocking criteria and required reviews passed without unresolved flags. | no | no |
| `PASSED_WITH_FLAGS` | All blocking criteria passed and only predeclared, accepted, propagated limitations remain. | no | no |
| `FAILED` | A blocking requirement or nonrecoverable execution condition failed; retry is policy-controlled. | no | no |
| `STALE` | Previously valid work is not current against present dependency versions. | no | no |
| `SUPERSEDED` | A newer task or artifact version formally replaced this identity; audit access remains. | no | no |
| `CANCELLED` | Authorized governance intentionally terminated this task identity. | no | no |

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
