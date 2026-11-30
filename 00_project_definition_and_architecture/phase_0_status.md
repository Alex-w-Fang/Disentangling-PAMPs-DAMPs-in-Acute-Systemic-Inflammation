# Phase 0 Status

## Freeze notice (2026-11-29)

The Phase 0 control plane is **FROZEN** by owner decision (see `P0-D012` in `phase_0_decision_log.md`).
Everything below records the state at freeze time; it is preserved, not abandoned. The RC0 gate and the
"separate principal" review requirement no longer govern the project. Paper 1 work is tracked with git,
an OSF pre-registration, and tests instead.

## Current truth (as of freeze)

- Phase: `P0 - Project Definition and Executable Architecture`
- Phase 0 state: `IN_PROGRESS`
- Current wave: `Wave A - Minimum control plane`
- Wave A implementation version: `0.3.1 corrected candidate`
- Wave A overall state: `CORRECTION_REQUIRED`
- P0-SG3-MS1 state: `CORRECTION_REQUIRED`
- Integrated automated validation: `PASS; not an approval`
- Signed independent technical review: `CORRECTION_REQUIRED; REREVIEW PENDING`
- Signed independent governance review: `PENDING`
- RC0: `NOT_READY`
- Runtime authority: `SQLite + signed append-only event chain`
- Reviewable history: `Git + deterministic control-plane exports`
- Baseline prototype: commit `bb7684c`, tag `wave-a-ms1-v0.2-prehardening`
- Baseline prototype disposition: `CORRECTION_REQUIRED; preserved pending formal supersession`
- Real evidence objects processed: `0`
- Dataset-specific execution: `PROHIBITED_PENDING_RC0`
- Phase 1 authorization: `PROHIBITED_PENDING_RC0`

## Implemented Wave A surface

All six coupled Wave A tasks now have executable contracts: state transitions, task schema, artifact
schema, dependency/invalidation rules, authoritative signed roles, and versioned locking/supersession.
The runtime derives roles, executor identity, facts, dependencies, artifact validity, and reviews from
the authority store. Callers cannot assert them in transition requests.

Automated validation covers 13 states, 34 declared legal transitions, 25 negative vectors, 13 permanent
adversarial vectors, 13 direct event-schema cases, 28 unit tests, and 10 integration tests. It includes
missing identity, missing executor identity, same-principal self-approval, stale and superseded invalidation,
no-evidence invalidation rejection, stale execution/review blocking, generated-event schema validation,
revision conflicts, cycle rejection, targeted invalidation, tampering, locking, supersession, and audit rebuild.

## Gate boundary

Automated `PASS` is not project approval. The corrected v0.3.1 candidate is ready for re-review, but the
operative independent verdict remains `CORRECTION_REQUIRED`. P0-SG3-MS1, Wave A, and RC0 cannot pass until
a separate technical and governance principal signs the re-review. No biological analysis is authorized.

## Source-of-truth rule

The live SQLite database is operational authority. Signed Git-tracked event exports and snapshots are
the reproducible audit/rebuild surface. This Markdown file is explanatory and cannot change workflow state.
