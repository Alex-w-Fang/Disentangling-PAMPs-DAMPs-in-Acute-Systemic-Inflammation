# Phase 0 / Wave A — Independent Review Synopsis

**Prepared for:** an independent reviewer who did not build this system.
**Compiled:** 2026-07-23
**Scope:** Phase 0 ("Project Definition and Executable Architecture") of the PAMPDAMP Triage project, current state as of tag `wave-a-v0.3.1-final-candidate-awaiting-rereview` (commit `1570a79`).

This document is a compiled orientation summary, not a review verdict. It exists so a reviewer can understand what has been built and what remains open without having to reconstruct project history from git log and scattered YAML/JSON.

---

## 1. What this project is trying to do at this stage

Phase 0 is **dataset-agnostic**. It is not allowed to touch real evidence, real cohorts, or produce any biological/clinical result. Its only job is to:

1. Lock the scientific contract (population, sampling, estimand, claim boundaries) — **not started**.
2. Build and prove an executable architecture (task states, schemas, dependency/staleness rules, roles, locking) that can be trusted to run the real science later — **partially built, under correction**.

Phase 0 completion is what unlocks **RC0** ("Project Contract and Execution-System Gate"), which in turn is what authorizes Phase 1 and any real dataset work. Nothing past RC0 is authorized yet.

## 2. Current top-level state

| Item | Status |
|---|---|
| Phase 0 | `IN_PROGRESS` |
| Wave A (minimum control plane) | `CORRECTION_REQUIRED` |
| RC0 | `NOT_READY` |
| Real evidence processing | `PROHIBITED_PENDING_RC0` |
| Phase 1 authorization | `PROHIBITED_PENDING_RC0` |
| Signed independent technical review | `CORRECTION_REQUIRED; REREVIEW PENDING` |
| Signed independent governance review | `PENDING` |

Source: `phase_0_status.md`, `phase_0_execution_manifest.yaml`.

## 3. What "Wave A" is and why it's the whole bottleneck

Wave A is a set of 6 coupled tasks (out of 35 total Phase 0 tasks) that together form the minimum control plane. **All 29 other Phase 0 tasks declare Wave A outputs as dependencies**, so nothing else in Phase 0 can start until Wave A clears review. Wave A is effectively 100% of what has been attempted so far; the scientific contract (SG1, SG2) and everything else is untouched (`NOT_READY`).

### Wave A task states

| Task | Title | State | Notes |
|---|---|---|---|
| P0-SG3-MS1 | Task states & legal transitions | `CORRECTION_REQUIRED` | corrected candidate passes internal tests; independent verdict not yet re-signed |
| P0-SG3-MS3 | Machine-readable task schema | `AWAITING_REVIEW` | automated pass, no independent review yet |
| P0-SG3-MS4 | Machine-readable artifact schema | `AWAITING_REVIEW` | same |
| P0-SG3-MS5 | Dependency/invalidation/staleness rules | `AWAITING_REVIEW` | same; MS1 provisionally depends on this |
| P0-SG5-MS1 | Executor/reviewer/validator/RC-authority roles | `AWAITING_REVIEW` | same; MS1 provisionally depends on this |
| P0-SG5-MS3 | Versioned locking & supersession | `AWAITING_REVIEW` | same |

**Important nuance:** `AWAITING_REVIEW` does not mean "no defects found" — it means automated validation passed but **no independent human/separate-principal review has happened at all yet** for those 5 tasks. Only MS1 has actually gone through an independent review cycle so far, and it came back `CORRECTION_REQUIRED`.

## 4. What has actually been implemented (Wave A surface)

Per `phase_0_status.md`, all six Wave A tasks now have executable contracts:

- State transitions, task schema, artifact schema, dependency/invalidation rules, authoritative signed roles, versioned locking/supersession.
- Runtime derives roles, executor identity, facts, dependencies, artifact validity, and review status from a durable authority store — callers cannot assert these values themselves in a transition request.
- **Identity/authority model** (`policies/roles_authority.yaml`): Ed25519-signed actor identity, missing/revoked identity is a hard reject, self-approval is prohibited (`principal_id` of approver ≠ executor), 7 authoritative roles defined (EXECUTOR, AUTOMATED_VALIDATOR, SCIENTIFIC_REVIEWER, TECHNICAL_STATISTICAL_REVIEWER, GOVERNANCE_SECURITY_REVIEWER, RC_AUTHORITY, SYSTEM_ORCHESTRATOR). `RC_AUTHORITY` is bound to `person:27fan`; `EXECUTOR` is bound to `service:codex`. GATE_CRITICAL risk paths require both TECHNICAL_STATISTICAL_REVIEWER and GOVERNANCE_SECURITY_REVIEWER sign-off plus RC_AUTHORITY approval.
- **Locking model** (`policies/versioned_lock_supersession.yaml`): a lock requires schema validity, current checksum, complete provenance, an independent signed review, a git commit, and RC_AUTHORITY. Locked artifacts cannot be edited in place (`TAMPER_REJECT`); replacement is new-version-only; predecessors are retained and staleness propagates downstream.
- **Runtime authority:** live SQLite database (excluded from git); Git tracks deterministic, hash-chained event exports/snapshots for audit/rebuild, not as a second live source of truth.
- **Automated validation coverage** (per the last run): 13 states, 34 declared legal transitions, 25 negative vectors, 13 permanent adversarial vectors, 13 direct event-schema cases, 28 unit tests, 10 integration tests. Covers missing identity, missing executor identity, self-approval, stale/superseded invalidation, no-evidence invalidation rejection, stale execution/review blocking, schema validation, revision conflicts, cycle rejection, targeted invalidation, tampering, locking, supersession, audit rebuild.

## 5. Defect history that produced the correction cycle

- **v0.2 baseline** (commit `bb7684c`, tag `wave-a-ms1-v0.2-prehardening`): adversarial review found (a) a transition could pass review with a **missing actor identity**, and (b) a genuinely stale dependency **failed to trigger the required invalidation transition**. Classified `CORRECTION_REQUIRED`. Preserved, not deleted, pending formal supersession. (`phase_0_decision_log.md`, entry P0-D008.)
- **v0.3.1 "corrected candidate"** (commit `b417fc0`, then finalized at `1570a79`): adds fail-closed identity reason codes, real stale/superseded invalidation evidence, permanent adversarial vectors, Draft 2020-12 JSON Schema validation of generated events, SQLite durability, idempotency, and optimistic revision control. Internal validation passes. **The prior independent verdict has not been superseded by a new independent sign-off** — it remains the operative verdict until a different technical and governance principal signs the re-review. (`phase_0_decision_log.md`, entry P0-D011; `reviews/p0_sg3_ms1_independent_review_response.md`.)

## 6. Independent verification performed for this synopsis

To avoid taking the self-reported "PASS" reports at face value (they were generated by the same automated agent that wrote the code), the following was independently re-run against the working tree at commit `1570a79`:

- Re-ran `scripts/validate_wave_a.py` from a clean throwaway virtualenv. Every regenerated report in `00_project_definition_and_architecture/reports/` was **byte-identical** to the committed version except the `validated_at` timestamp — i.e. the automated PASS is reproducible, not hand-edited.
- Ran the full test suite: `pytest tests/` → **38 passed, 34 subtests passed** (matches the claimed 28 unit + 10 integration tests).
- Working tree was left clean (regenerated report timestamps reverted via `git checkout`).

**Conclusion of this check:** the engineering claims are internally consistent and reproducible. This is *not* a substitute for the required independent technical/governance review — it only confirms the automated layer isn't fabricated.

## 7. Specific open item: MS1's provisional cross-references

P0-SG3-MS1 currently borrows two things provisionally, and cannot close until both are reconciled (`phase_0_decision_log.md` P0-D007; `phase_0_execution_manifest.yaml`):

| Provisional reference | Authority task | Authority task's own state |
|---|---|---|
| Role identifiers | P0-SG5-MS1 | `AWAITING_REVIEW` (not yet independently reviewed) |
| Staleness/invalidation detail | P0-SG3-MS5 | `AWAITING_REVIEW` (not yet independently reviewed) |

This is circular in practice: MS1 needs these two tasks finalized, but they are themselves waiting on the same unstarted independent review process. MS1's internal milestone `A5` ("finalize transition rules after reconciliation") is still `PENDING`.

## 8. Documents under scrutiny (file index)

All paths relative to project root.

**P0-SG3-MS1 — task states/transitions**
```
00_project_definition_and_architecture/02_execution_contract/sg3_state_task_artifact_dependency/task_state_model.yaml
00_project_definition_and_architecture/02_execution_contract/sg3_state_task_artifact_dependency/task_state_model.md
00_project_definition_and_architecture/02_execution_contract/sg3_state_task_artifact_dependency/task_state_transition_table.csv
00_project_definition_and_architecture/schemas/task_state_transition_event.schema.json
00_project_definition_and_architecture/tests/test_vectors/legal_state_transitions.yaml
00_project_definition_and_architecture/tests/test_vectors/illegal_state_transitions.yaml
00_project_definition_and_architecture/tests/test_vectors/adversarial_state_transitions.yaml
00_project_definition_and_architecture/reports/task_state_validation.json        (superseded, retained as invalidated)
00_project_definition_and_architecture/reports/task_state_validation_v2.json     (current)
00_project_definition_and_architecture/reports/p0_sg3_ms1_corrective_action_report.json
00_project_definition_and_architecture/reviews/p0_sg3_ms1_independent_review_response.md
src/control_plane/task_state_machine.py
tests/unit/test_task_state_machine.py
tests/unit/test_transition_event_schema.py
scripts/validate_task_state_model.py
```

**P0-SG3-MS3 — task schema**
```
00_project_definition_and_architecture/schemas/task.schema.json
00_project_definition_and_architecture/templates/task.template.yaml
00_project_definition_and_architecture/02_execution_contract/sg3_state_task_artifact_dependency/task_contract.md
00_project_definition_and_architecture/tests/fixtures/valid_task_examples.yaml
00_project_definition_and_architecture/tests/fixtures/invalid_task_examples.yaml
00_project_definition_and_architecture/reports/task_schema_validation.json
```

**P0-SG3-MS4 — artifact schema**
```
00_project_definition_and_architecture/schemas/artifact.schema.json
00_project_definition_and_architecture/templates/artifact.template.yaml
00_project_definition_and_architecture/02_execution_contract/sg3_state_task_artifact_dependency/artifact_contract.md
00_project_definition_and_architecture/tests/fixtures/valid_artifact_examples.yaml
00_project_definition_and_architecture/tests/fixtures/invalid_artifact_examples.yaml
00_project_definition_and_architecture/reports/artifact_schema_validation.json
```

**P0-SG3-MS5 — dependency/invalidation/staleness rules**
```
00_project_definition_and_architecture/schemas/dependency_edge.schema.json
00_project_definition_and_architecture/policies/invalidation_policy.yaml
00_project_definition_and_architecture/02_execution_contract/sg3_state_task_artifact_dependency/dependency_invalidation_model.md
00_project_definition_and_architecture/tests/test_vectors/staleness_propagation_cases.yaml
00_project_definition_and_architecture/reports/dependency_rule_validation.json
```

**P0-SG5-MS1 — roles/authority**
```
00_project_definition_and_architecture/policies/roles_authority.yaml
00_project_definition_and_architecture/03_governance/sg5_review_lock_change_recovery/roles_authority.md
00_project_definition_and_architecture/templates/reviewer_assignment.template.yaml
00_project_definition_and_architecture/reports/roles_authority_validation.json
```

**P0-SG5-MS3 — versioned locking/supersession**
```
00_project_definition_and_architecture/policies/versioned_lock_supersession.yaml
00_project_definition_and_architecture/schemas/lock_record.schema.json
00_project_definition_and_architecture/schemas/supersession_record.schema.json
00_project_definition_and_architecture/03_governance/sg5_review_lock_change_recovery/versioned_lock_supersession.md
00_project_definition_and_architecture/tests/test_vectors/lock_supersession_cases.yaml
00_project_definition_and_architecture/reports/lock_supersession_validation.json
```

**Cross-cutting / orientation files**
```
00_project_definition_and_architecture/PHASE_0.md                       (canonical Phase 0 spec)
00_project_definition_and_architecture/phase_0_status.md                (human-readable rollup — not source of truth)
00_project_definition_and_architecture/phase_0_decision_log.md          (D001–D011; defect and rationale history)
00_project_definition_and_architecture/phase_0_execution_manifest.yaml  (machine-readable state for all 35 tasks)
00_project_definition_and_architecture/schemas/review_record.schema.json (schema the signed review record must conform to)
```

## 9. What is *not* yet done (in scope for Phase 0, not started)

- All of SG1 (target population, sampling context, triage decision, error/abstention policy, primary estimand, secondary questions/prohibited claims) — `NOT_READY`.
- All of SG2 (eligible evidence classes, reference-standard layer, transportability layer, analysis roles, minimum viable paper, out-of-scope boundary) — `NOT_READY`.
- P0-SG3-MS2 (evidence-state model), P0-SG3-MS6 (dependency-graph cycle validation) — `NOT_READY`.
- All of SG4 (evidence registry, capability descriptors, registry selectors, result/provenance manifests, lifecycle fields) — `NOT_READY`.
- P0-SG5-MS2 (review-path policy), MS4 (change control), MS5 (recovery/retry/rollback), MS6 (access/privacy) — `NOT_READY`.
- All of SG6 (six synthetic end-to-end lifecycle tests: standard task run, review/correction cycle, supersession/staleness propagation, partial-failure recovery, synthetic RC gate, CLI surface validation) — `NOT_READY`.

## 10. What a review would need to sign off on to unblock Wave A

Per `policies/roles_authority.yaml`, Wave A tasks are `GATE_CRITICAL`, which requires:
1. `TECHNICAL_STATISTICAL_REVIEWER` sign-off, and
2. `GOVERNANCE_SECURITY_REVIEWER` sign-off, and
3. `RC_AUTHORITY` approval (bound to `person:27fan` — i.e. the project owner, not the executor).

None of these three signatures exist yet for any Wave A task. That is the single concrete action that would move Wave A (and, transitively, the rest of Phase 0) forward.
