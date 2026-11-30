# Phase 0 Decision Log

## P0-D001 - Canonical specification location

- Date: 2026-07-21
- Decision: The supplied implementation specification is preserved verbatim as `PHASE_0.md` under `00_project_definition_and_architecture`.
- Reason: The specification explicitly designates that path as the canonical human-readable Phase 0 contract.
- Status: Active

## P0-D002 - Bootstrap serialization format

- Date: 2026-07-21
- Decision: Bootstrap `.yaml` artifacts use JSON-compatible YAML.
- Reason: JSON is a strict machine-readable subset accepted by YAML 1.2 parsers and can be validated without introducing an unapproved parser dependency.
- Status: Active
- Reconsideration trigger: P0-SG4 or the CLI locks a different serialization profile.

## P0-D003 - Dataset-agnostic execution boundary

- Date: 2026-07-21
- Decision: No real evidence, cohort identifiers, accession identifiers, or dataset-specific processing is allowed before RC0 authorization.
- Reason: This is a blocking Phase 0 contract requirement.
- Status: Locked by the source specification

## P0-D004 - Independent review boundary

- Date: 2026-07-21
- Decision: Passing automated validation moves P0-SG3-MS1 only to `AWAITING_REVIEW`; it does not constitute task PASS.
- Reason: P0-SG3-MS1 is gate-critical and requires an independent technical review.
- Status: Active


## P0-D005 - Executable enforcement is required for MS1 implementation

- Date: 2026-07-21
- Decision: P0-SG3-MS1 is not implemented by documentation and test-vector structure alone. It must include an executable fail-closed transition engine, transition-event schema, and unit tests.
- Reason: The task acceptance criteria require roles, evidence, review events, staleness, supersession, and illegal transitions to be actively enforced.
- Status: Active

## P0-D006 - Wave A is a coupled mini-DAG

- Date: 2026-07-21
- Decision: The six Wave A tasks may overlap, but their final completion is gated by cross-reference consistency and integrated Wave A validation.
- Reason: MS1 consumes roles from P0-SG5-MS1 and staleness detail from P0-SG3-MS5; P0-SG5-MS3 consumes artifact version/checksum fields from P0-SG3-MS4.
- Status: Active
- Implementation rule: Cross-reference gates are recorded separately from accepted-task DAG edges when a formal edge would introduce a false cycle.

## P0-D007 - Provisional MS1 authority boundaries

- Date: 2026-07-21
- Decision: MS1 may enforce the required Wave A role identifiers and lifecycle staleness hooks provisionally.
- Reason: This permits executable development and review while preserving SG5-MS1 and SG3-MS5 as the final authorities.
- Status: Active
- Blocking condition: MS1 cannot pass until both provisional references are reconciled.

## P0-D008 - Preserve and correct the v0.2 prototype

- Date: 2026-07-22
- Decision: Preserve the original 19-file prototype in commit `bb7684c` and tag `wave-a-ms1-v0.2-prehardening`; classify its implementation as `CORRECTION_REQUIRED` after adversarial review.
- Reason: Missing identity could pass review and a genuinely stale dependency blocked the required invalidation transition.
- Status: Active; formal supersession waits for signed independent review of v0.3.

## P0-D009 - Transactional and signed authority

- Date: 2026-07-22
- Decision: SQLite is the sole live operational authority; Ed25519 signatures bind requests to registered actors and `principal_id` enforces self-approval separation.
- Reason: Caller-supplied roles, conditions, and artifact labels are not sufficient evidence.
- Status: Implemented, automated validation passed, independent review pending.

## P0-D010 - Git-tracked deterministic audit exports

- Date: 2026-07-22
- Decision: The runtime database is excluded from Git; deterministic snapshots and hash-chained event exports are tracked and can reconstruct the database.
- Reason: This supports lateral manuscript edits, durable review, and recovery without making YAML prose a second live authority.
- Status: Implemented, automated validation passed, independent review pending.

## P0-D011 - Internal PASS cannot clear the corrective-review verdict

- Date: 2026-07-22
- Decision: Keep P0-SG3-MS1, Wave A, and RC0 in `CORRECTION_REQUIRED` / `NOT_READY` despite a passing corrected-candidate test suite.
- Reason: The prior independent verdict remains authoritative until a separate technical and governance principal signs re-review. The original internal report is retained as invalidated and replaced by `task_state_validation_v2.json`.
- Corrective scope: Require real stale/superseded or verified change evidence, reject missing actor/executor and unauthorized roles with stable codes, validate actual generated events with Draft 2020-12 JSON Schema, and retain adversarial cases permanently.
- Status: Corrective implementation complete; signed independent re-review pending.

## P0-D012 - Freeze the control plane; switch to git + OSF pre-registration

- Date: 2026-11-29
- Decision: Freeze the Wave A control plane at tag `control-plane-frozen-2026-11-29` (on top of `wave-a-v0.3.1-final-candidate-awaiting-rereview`). No further development. RC0 no longer gates real-data work.
- Reason: The project is solo and independent. The self-approval ban (`principal_id` separation) means the GATE_CRITICAL reviews can never be signed, so RC0, and with it all real-data work, would stay blocked indefinitely. Journals evaluate pre-registration, public code, and reporting standards (PROBAST+AI), not signed event chains.
- Replacement: git history plus tags for provenance; an OSF pre-registration of the Paper 1 protocol, filed before any expression data is analyzed; locked external-validation cohorts; tests for the analysis code.
- What carries over: the scientific content of `PHASE_0.md` SG1/SG2 (target use, estimand, claim boundaries) becomes the Paper 1 protocol.
- Status: Active
- Reconsideration trigger: a second independent reviewer or institution joins and wants formal gated governance.

