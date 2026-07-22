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
