# Phase 0 Status

## Current truth

- Phase: `P0 - Project Definition and Executable Architecture`
- Current wave: `Wave A - Minimum control plane`
- Wave A implementation version: `0.3.0`
- Wave A task states: `AWAITING_REVIEW`
- Integrated automated validation: `PASS`
- Signed independent technical review: `PENDING`
- Signed independent governance review: `PENDING`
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

Automated validation covers 13 states, 34 declared legal transitions, 25 negative vectors, strict
task/artifact fixtures, missing identity, same-principal self-approval, concurrent revision conflicts,
cycle rejection, real stale-upstream invalidation, unrelated branches, checksum tampering, locking,
supersession, audit export, and database reconstruction.

## Gate boundary

Automated `PASS` is not project approval. Every Wave A task remains `AWAITING_REVIEW`. Formal v0.2
supersession and Wave A completion require signed independent technical and governance review under
the new authority. No biological analysis is authorized.

## Source-of-truth rule

The live SQLite database is operational authority. Signed Git-tracked event exports and snapshots are
the reproducible audit/rebuild surface. This Markdown file is explanatory and cannot change workflow state.
