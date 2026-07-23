# Phase 0 — Project Definition and Executable Architecture

## Document status

**Implementation specification — ready to begin**

This document expands Phase 0 of the multicohort benchmark plan into an execution-ready specification. It preserves the approved hierarchy:

```text
Phase 0
└── Step Groups (SGs)
    └── Micro-steps (MSs)
        ├── one defined purpose
        ├── one principal decision or operation
        ├── explicit output files
        ├── machine-evaluable acceptance criteria
        └── review and versioning requirements

Phase 0 completion
→ RC0 — Project Contract and Execution-System Gate
```

Phase 0 is intentionally **dataset-agnostic**. It defines the scientific contract and the execution system, but it does not register, download, transform, inspect, or analyze real evidence sources. Only synthetic fixtures may be used during this phase.

---

# 1. Phase purpose

Phase 0 has two inseparable purposes.

1. **Scientific definition:** lock what the project is trying to estimate, in whom, under what sampling context, for which triage decision, and within what claim boundary.
2. **Executable architecture:** prove that the CLI can represent tasks, validate artifacts, control dependencies, perform independent review, supersede locked outputs, propagate staleness, recover from failure, and issue an RC verdict.

The phase exists to prevent two common implementation failures:

- beginning evidence processing before the scientific target is stable; and
- building scientific workflows on an execution system that cannot reliably detect stale, invalid, incomplete, or improperly reviewed outputs.

## Phase 0 does not authorize

Phase 0 does **not** authorize:

- real evidence discovery or screening;
- dataset-specific logic in the master workflow;
- real source-file acquisition;
- phenotype mapping of actual subjects or samples;
- quality-control exclusions;
- model development;
- primary result generation;
- claims about diagnostic or clinical performance.

These activities begin only after RC0 authorizes the next section of the project.

---

# 2. Phase-level outputs

Phase 0 must produce the following locked artifact families:

| Artifact family | Purpose |
|---|---|
| Scientific charter | Defines the scientific question, target use, estimand, scope, and prohibited claims. |
| Execution contract | Defines task states, evidence states, task and artifact schemas, dependencies, and invalidation. |
| Registry and manifest architecture | Defines how future evidence objects, capabilities, inputs, results, and provenance will be represented. |
| Governance contract | Defines roles, review paths, locks, change control, recovery, access, and privacy. |
| Synthetic lifecycle evidence | Proves that the architecture works end to end before it is trusted with real evidence. |
| RC0 package | Integrates all Phase 0 artifacts and records the authorization verdict. |

## Phase-level orchestration files

These files are created when Phase 0 begins. They are orchestration artifacts, not separate scientific micro-steps.

```text
00_project_definition_and_architecture/
├── PHASE_0.md
├── phase_0_execution_manifest.yaml
├── phase_0_artifact_index.yaml
├── phase_0_dependency_graph.yaml
├── phase_0_status.md
└── phase_0_decision_log.md
```

### Purpose of each phase-level file

| File | Purpose |
|---|---|
| `PHASE_0.md` | Canonical human-readable Phase 0 specification. This document should become that file. |
| `phase_0_execution_manifest.yaml` | Lists every required P0 task, dependency, risk class, executor role, reviewer role, and expected output. |
| `phase_0_artifact_index.yaml` | Tracks every Phase 0 artifact ID, path, producer, version, status, checksum, and consumer. |
| `phase_0_dependency_graph.yaml` | Records the machine-readable P0 task and artifact DAG. |
| `phase_0_status.md` | Human-readable status summary generated from machine states; it is not the source of truth. |
| `phase_0_decision_log.md` | Records consequential architectural and scientific decisions, rejected alternatives, and change-request references. |

`MS0` is not added merely to create administrative work. If the CLI generates these orchestration artifacts, it may record that action as a system event rather than as a scientific micro-step.

---

# 3. Repository layout

The following directory structure is the required Phase 0 target. Exact implementation code may be stored elsewhere, but the logical artifact locations must remain stable.

```text
00_project_definition_and_architecture/
├── PHASE_0.md
├── phase_0_execution_manifest.yaml
├── phase_0_artifact_index.yaml
├── phase_0_dependency_graph.yaml
├── phase_0_status.md
├── phase_0_decision_log.md
│
├── 01_scientific_contract/
│   ├── sg1_target_use/
│   └── sg2_scientific_scope/
│
├── 02_execution_contract/
│   ├── sg3_state_task_artifact_dependency/
│   └── sg4_registry_capability_manifest/
│
├── 03_governance/
│   └── sg5_review_lock_change_recovery/
│
├── 04_synthetic_pilot/
│   └── sg6_synthetic_lifecycle/
│
├── schemas/
├── templates/
├── policies/
├── tests/
│   ├── fixtures/
│   ├── expected/
│   └── test_vectors/
├── reports/
├── manifests/
├── security/
└── RC0/
```

The same logical file must not be duplicated across directories. A human-readable document may summarize a machine-readable contract, but the machine-readable contract remains authoritative for CLI evaluation.

---

# 4. Artifact and file conventions

## 4.1 File-format rules

| Format | Use |
|---|---|
| `.md` | Rationale, interpretation, policy explanation, review summaries, and human-readable specifications. |
| `.yaml` | Machine-readable policies, manifests, controlled vocabularies, state tables, selectors, and configuration. |
| `.schema.json` | Formal validation schemas for tasks, artifacts, registry records, manifests, and governance records. |
| `.json` | Machine-generated validation results, reports, gate evaluations, and verdicts. |
| `.jsonl` | Append-only event streams, run logs, and task-state histories. |
| `.csv` | Flat decision matrices intended for review or tabular reconciliation. |
| `.dot` | Optional dependency-graph visualization generated from the authoritative YAML graph. |

## 4.2 Required metadata

Every versioned Phase 0 artifact must expose or be linked to the following metadata:

```yaml
artifact_id:
artifact_type:
schema_version:
producer_task:
consumer_tasks:
source_artifact_hashes:
content_checksum:
version:
status:
created_at:
created_by_role:
review_status:
sensitivity_classification:
```

## 4.3 Naming rules

1. Task IDs use `P0-SG#-MS#`.
2. Artifact IDs use `P0-SG#-MS#-A#`.
3. File names are descriptive and stable; version numbers belong in metadata rather than in ad hoc file names unless a locked archive is being retained.
4. A locked artifact is never edited in place.
5. A replacement artifact receives a new version and a supersession record.
6. Real dataset names, accession IDs, or cohort identities are prohibited in Phase 0 master contracts and tests.

## 4.4 Status rule

A file existing on disk does not mean that the task passed.

```text
PROCESS_EXIT_SUCCESS
+ schema validation
+ content acceptance criteria
+ provenance and checksum completion
+ required review
= TASK SUCCESS
```

---

# 5. Execution order

Phase 0 is linear for review but partially parallel for implementation.

## Wave A — Establish the minimum control plane

```text
P0-SG3-MS1  Task states and legal transitions
P0-SG3-MS3  Task schema
P0-SG3-MS4  Artifact schema
P0-SG3-MS5  Dependency, invalidation, and staleness rules
P0-SG5-MS1  Roles and authority
P0-SG5-MS3  Versioned locking and supersession
```

These tasks establish the minimum architecture required to execute and review the remaining work safely.

## Wave B — Complete the execution and governance contracts

```text
Remaining P0-SG3 tasks
All P0-SG4 tasks
Remaining P0-SG5 tasks
```

## Wave C — Lock the scientific contract

```text
All P0-SG1 tasks
All P0-SG2 tasks
```

SG1 and SG2 may proceed in parallel with Waves A and B, but their final artifacts must use the task, artifact, review, and lock contracts produced by the execution architecture.

## Wave D — Prove the lifecycle

```text
All P0-SG6 tasks
```

The pilot may use only synthetic objects. It must demonstrate standard execution, independent review, correction, supersession, invalidation, recovery, idempotency, and RC evaluation.

## Wave E — Integrate and gate

```text
Close SG1–SG6
→ assemble RC0 package
→ run automated RC0 checks
→ complete independent reviews
→ issue RC0 verdict
```

---

# 6. P0-SG1 — Target Use and Primary Scientific Question

## SG purpose

SG1 defines the exact scientific and clinical target of the project. Its purpose is to prevent the benchmark from becoming an undefined comparison among heterogeneous disease categories, specimen contexts, and analytical endpoints.

SG1 answers six questions:

1. Who is the intended target population?
2. When is blood sampled relative to presentation and treatment?
3. What decision is the benchmark meant to inform?
4. What errors matter clinically?
5. What is the primary contrast and estimand?
6. What questions and claims are secondary or prohibited?

## SG inputs

- approved project concept;
- primary scientific question from the master plan;
- Phase 0 task and artifact templates once available;
- no dataset-specific evidence.

## SG principal exit artifacts

```text
01_scientific_contract/sg1_target_use/
├── target_population.md
├── target_population.yaml
├── sampling_context.md
├── sampling_context.yaml
├── triage_decision_specification.md
├── triage_decision_specification.yaml
├── clinical_error_consequence_matrix.csv
├── error_and_abstention_policy.md
├── primary_contrast.yaml
├── primary_estimand.yaml
├── estimand_rationale.md
├── secondary_questions.yaml
├── prohibited_claims.md
├── target_use_specification.md
├── scientific_charter.md
└── sg1_close_report.json
```

---

## P0-SG1-MS1 — Define the target population and clinical setting

### Purpose

Define the population to which the benchmark question applies without assuming that every future evidence source will fit that population. This micro-step prevents later analyses from conflating fundamentally different care settings, age groups, immune states, or disease contexts.

### Required work

The specification must define:

- intended clinical presentation;
- care setting or allowable setting classes;
- age-scope policy;
- immune-status scope;
- inclusion and exclusion concepts at the population level;
- subject-level unit of interest;
- boundaries between the target population and secondary populations;
- variables that may modify, restrict, or stratify the target population later.

The specification must remain conceptual and must not name evidence sources.

### Files created

1. `target_population.md`
   - Human-readable rationale, target-population definition, unresolved assumptions, and rejected alternatives.
2. `target_population.yaml`
   - Machine-readable target-population fields and controlled scope states.

### Minimum machine-readable fields

```yaml
target_population_id:
clinical_presentation:
care_setting_classes:
age_scope:
immune_status_scope:
required_population_characteristics:
excluded_population_characteristics:
secondary_population_classes:
unit_of_interest:
allowed_modifiers:
prohibited_scope_expansions:
status:
version:
```

### Acceptance criteria

- target population is specific enough to evaluate future eligibility;
- primary and secondary populations are distinguishable;
- no named dataset, cohort, or accession is embedded;
- no unresolved `TBD` remains in gate-critical fields;
- Markdown and YAML specifications are semantically consistent;
- scientific review passes.

### Risk and review

**Risk class:** Gate-critical scientific definition  
**Required review:** Independent scientific review and RC-authority acceptance at RC0

---

## P0-SG1-MS2 — Define blood-sampling time point and permissible treatment context

### Purpose

Define when the molecular measurement is intended to occur relative to clinical presentation, diagnosis, treatment, surgery, trauma, or other relevant events. This prevents time and treatment from becoming hidden phenotype definitions.

### Required work

The specification must define:

- intended sampling window;
- acceptable pre-treatment and post-treatment contexts;
- how prior antimicrobial, anti-inflammatory, immunosuppressive, surgical, or supportive treatment is represented;
- whether repeated measurements are allowed and how the index sample is identified;
- acceptable timing uncertainty;
- contexts that are reference-standard eligible, clinical-spectrum eligible, sensitivity-only, or prohibited.

### Files created

1. `sampling_context.md`
   - Human-readable sampling rationale and timing/treatment boundary.
2. `sampling_context.yaml`
   - Machine-readable sampling-window and treatment-context rules.

### Minimum machine-readable fields

```yaml
index_event:
preferred_sampling_window:
allowed_sampling_windows:
prohibited_sampling_windows:
treatment_context_states:
index_sample_rule:
repeated_measure_policy:
timing_uncertainty_policy:
analysis_layer_eligibility_by_context:
status:
version:
```

### Acceptance criteria

- sampling window is defined relative to an explicit index event;
- pre-treatment and post-treatment contexts are not silently pooled;
- repeated-measure handling is defined;
- timing uncertainty has a representation rule;
- every defined treatment context maps to an allowed analysis role or exclusion;
- scientific review passes.

### Risk and review

**Risk class:** Gate-critical scientific definition  
**Required review:** Independent clinical/scientific review

---

## P0-SG1-MS3 — Define the intended triage decision

### Purpose

Define what the benchmark is intended to do in practice. A statistically strong model can still be clinically meaningless if the intended action is unspecified.

### Required work

The specification must select and define one primary decision function, such as:

- rule-out;
- rule-in;
- prioritization for further testing;
- escalation or de-escalation support;
- abstaining when evidence is insufficient.

It must also define:

- decision maker;
- decision point;
- information available at that point;
- comparator or baseline decision process;
- expected output form;
- what the benchmark must not be interpreted as deciding.

### Files created

1. `triage_decision_specification.md`
   - Human-readable intended-use statement and clinical workflow position.
2. `triage_decision_specification.yaml`
   - Machine-readable decision-function contract.

### Minimum machine-readable fields

```yaml
primary_decision_function:
decision_maker:
decision_point:
available_information_boundary:
comparison_standard:
output_type:
required_abstention_support:
unsupported_decisions:
status:
version:
```

### Acceptance criteria

- exactly one primary decision function is selected;
- secondary decision functions are labeled nonprimary;
- the decision point and information boundary are explicit;
- unsupported clinical actions are stated;
- the intended-use statement can be evaluated against future analyses;
- scientific review passes.

### Risk and review

**Risk class:** Gate-critical scientific definition  
**Required review:** Independent scientific and clinical review

---

## P0-SG1-MS4 — Define consequences of false positives, false negatives, and no-calls

### Purpose

Translate the intended decision into an explicit error model. This micro-step ensures that performance metrics and operating points will later be interpreted according to actual decision consequences rather than selected after results are observed.

### Required work

The error policy must define:

- false-positive consequence;
- false-negative consequence;
- incorrect subtype consequence where relevant;
- abstention/no-call consequence;
- acceptable use of sensitivity, specificity, predictive values, likelihood ratios, calibration, and decision-analytic measures;
- whether asymmetrical error costs are expected;
- acceptable no-call or abstention behavior as a future protocol target;
- which consequences are clinically grounded versus provisional.

### Files created

1. `clinical_error_consequence_matrix.csv`
   - Tabular matrix linking decision outcomes to consequences, severity, and preferred metrics.
2. `error_and_abstention_policy.md`
   - Rationale and interpretation rules for errors and no-calls.

### Required CSV columns

```text
outcome_type
true_state
predicted_or_action_state
clinical_consequence
relative_severity
preferred_metric
acceptable_interpretation
provisional_or_locked
review_status
```

### Acceptance criteria

- false positives, false negatives, and no-calls are all covered;
- consequence asymmetry is explicitly stated or explicitly rejected;
- future threshold selection cannot be justified solely by maximizing a generic score;
- the policy distinguishes clinical rationale from provisional assumptions;
- scientific review passes.

### Risk and review

**Risk class:** Gate-critical clinical interpretation  
**Required review:** Independent scientific/clinical review

---

## P0-SG1-MS5 — Define the primary contrast and primary estimand

### Purpose

Lock the central quantity the paper will attempt to estimate before evidence selection and analysis begin. This is the most important scientific contract in Phase 0.

### Required work

The primary contrast specification must define:

- target states being compared;
- comparison direction;
- analysis layer in which the contrast is intended to operate;
- required label-confidence class;
- target population and sampling context inherited from MS1–MS2;
- unit of statistical independence;
- target quantity;
- performance or effect endpoint family;
- uncertainty representation;
- conditions under which the estimand becomes non-estimable or changes scope.

The estimand must not be reduced to “train a classifier.” It must define what quantity is being estimated and under which population and evaluation conditions.

### Files created

1. `primary_contrast.yaml`
   - Machine-readable definition of the primary state comparison.
2. `primary_estimand.yaml`
   - Machine-readable estimand contract.
3. `estimand_rationale.md`
   - Human-readable justification, assumptions, alternatives, and non-estimable conditions.

### Minimum primary-contrast fields

```yaml
contrast_id:
target_state:
comparator_state:
contrast_direction:
intended_analysis_layer:
minimum_label_confidence:
target_population_ref:
sampling_context_ref:
unit_of_independence:
required_clinical_differential:
prohibited_substitutions:
status:
version:
```

### Minimum estimand fields

```yaml
estimand_id:
population:
exposure_or_index_state:
comparator:
outcome_or_target_quantity:
summary_measure_family:
evaluation_domain:
unit_of_independence:
uncertainty_method_requirement:
missing_data_scope:
intercurrent_event_policy:
non_estimable_conditions:
permitted_scope_reductions:
status:
version:
```

### Acceptance criteria

- primary contrast is singular and unambiguous;
- target population, sampling context, and intended use are referenced rather than redefined inconsistently;
- unit of statistical independence is specified;
- non-estimable and scope-reduction conditions are explicit;
- no metric is selected merely because it is conventional;
- primary estimand and contrast pass independent scientific and technical/statistical review;
- both artifacts are lockable under the versioned-lock policy.

### Risk and review

**Risk class:** Gate-critical scientific and statistical definition  
**Required review:** Independent scientific review, independent technical/statistical review, and RC authority

---

## P0-SG1-MS6 — Define secondary questions and prohibited claims

### Purpose

Preserve useful secondary analyses without allowing them to replace the primary question after results are known. This micro-step also sets explicit language boundaries for later manuscript claims.

### Required work

Define:

- secondary contrasts;
- biological sanity checks;
- exploratory analyses;
- descriptive-only questions;
- questions deferred to future projects;
- prohibited diagnostic, causal, generalization, prospective-validation, or deployment claims;
- conditions required before a prohibited claim could be reconsidered.

### Files created

1. `secondary_questions.yaml`
   - Machine-readable question inventory with role and priority.
2. `prohibited_claims.md`
   - Human-readable claim boundary and examples of disallowed language.

### Minimum secondary-question fields

```yaml
question_id:
question_text:
analysis_role:
priority:
relationship_to_primary:
minimum_evidence_requirements:
allowed_claim_scope:
status:
```

### Acceptance criteria

- every nonprimary question has an explicit role;
- healthy/noninflamed comparisons are not allowed to substitute for the headline triage contrast;
- final classifier development remains outside current authorization;
- prospective or confirmatory clinical-validation language is prohibited unless separately authorized and supported;
- prohibited claims are specific enough for later claim-audit automation;
- scientific review passes.

### Risk and review

**Risk class:** Elevated scientific scope control  
**Required review:** Independent scientific review

---

## SG1 closure package

### Files created at SG closure

1. `target_use_specification.md`
   - Integrated statement combining MS1–MS5 without changing their locked meanings.
2. `scientific_charter.md`
   - Concise authoritative charter covering primary question, target use, contrast, estimand, secondary scope, and prohibited claims.
3. `sg1_close_report.json`
   - Machine-evaluable closure report.

### SG1 closure criteria

```yaml
all_required_ms_passed: true
all_required_artifacts_schema_valid: true
scientific_charter_consistent_with_source_artifacts: true
target_population_locked: true
sampling_context_locked: true
primary_decision_function_locked: true
primary_contrast_locked: true
primary_estimand_locked: true
unresolved_gate_critical_tbd_count: 0
hard_coded_dataset_identity_count: 0
required_independent_reviews_complete: true
```

---

# 7. P0-SG2 — Scientific Scope and Evaluation Layers

## SG purpose

SG2 converts the target-use contract into a bounded project scope. It defines what kinds of phenotypes, specimens, modalities, platforms, and analysis layers may be considered later without presuming that any particular evidence source is eligible.

The SG exists to prevent scope inflation, opportunistic pooling, and accidental conversion of a benchmark/resource paper into an unauthorized classifier-development project.

## SG principal exit artifacts

```text
01_scientific_contract/sg2_scientific_scope/
├── eligible_evidence_classes.yaml
├── scientific_scope_rationale.md
├── reference_standard_layer.yaml
├── reference_standard_layer.md
├── clinical_spectrum_layer.yaml
├── clinical_spectrum_layer.md
├── analysis_roles.yaml
├── role_assignment_rules.md
├── minimum_viable_paper.md
├── deliverable_boundary.yaml
├── downstream_authorization_boundary.md
├── out_of_scope.yaml
├── project_scope_specification.md
├── project_scope_specification.yaml
└── sg2_close_report.json
```

---

## P0-SG2-MS1 — Define eligible phenotype, specimen, modality, and platform classes

### Purpose

Define which classes of evidence the project may later screen without assuming analytical comparability. Eligibility for discovery is not the same as eligibility for analysis.

### Required work

Define allowable classes for:

- broad infectious, sterile-inflammatory, mixed, uncertain, healthy, and noninflamed states;
- infectious and sterile subtypes;
- blood-derived specimen classes;
- measurement modalities;
- measurement levels;
- raw and processed input representations;
- platform and processing families;
- human-subject restrictions;
- classes that are discoverable but cannot enter the primary benchmark without later justification.

### Files created

1. `eligible_evidence_classes.yaml`
2. `scientific_scope_rationale.md`

### Acceptance criteria

- classes are capability-based, not identity-based;
- discovery eligibility is separated from analytical eligibility;
- phenotype, specimen, modality, platform, and representation are separate fields;
- prohibited specimen or evidence classes are explicit;
- no real evidence source is named;
- scientific review passes.

### Risk and review

**Risk class:** Gate-critical scope definition  
**Required review:** Independent scientific review

---

## P0-SG2-MS2 — Define the reference-standard benchmark layer

### Purpose

Define the high-label-confidence layer used to determine whether a reproducible biological signal exists under the strongest available outcome definitions.

### Required work

Define:

- purpose of the reference-standard layer;
- minimum phenotype-confidence requirement;
- permissible sampling and treatment contexts;
- acceptable uncertainty and unresolved-case handling;
- required independence and comparability conditions;
- prohibited pooling rules;
- allowable outputs and claim scope;
- distinction from prospective clinical validation.

### Files created

1. `reference_standard_layer.yaml`
2. `reference_standard_layer.md`

### Acceptance criteria

- entry requirements are explicit but do not pre-adjudicate actual evidence;
- unresolved and probable states cannot enter by convenience;
- the layer cannot be described as prospective or confirmatory clinical validation;
- outputs and allowed claims are bounded;
- scientific review passes.

### Risk and review

**Risk class:** Gate-critical analysis-layer definition  
**Required review:** Independent scientific and technical/statistical review

---

## P0-SG2-MS3 — Define the clinical-spectrum transportability layer

### Purpose

Define a separate evaluation layer for probable, treated, mixed, culture-negative, uncertain, or otherwise clinically realistic presentations.

### Required work

Define:

- purpose of clinical-spectrum transportability;
- allowable phenotype-confidence classes;
- mixed and uncertain-state handling;
- treatment and timing contexts;
- evaluation objectives;
- required separation from the reference-standard benchmark;
- expected performance-loss, calibration, and abstention analyses;
- prohibited pooling for sample-size inflation.

### Files created

1. `clinical_spectrum_layer.yaml`
2. `clinical_spectrum_layer.md`

### Acceptance criteria

- clinical-spectrum cases cannot be silently pooled into the reference-standard benchmark;
- transportability objectives are distinct from signal-existence objectives;
- mixed, uncertain, and treated states have explicit representations;
- unsupported settings can receive a no-use outcome;
- scientific review passes.

### Risk and review

**Risk class:** Gate-critical analysis-layer definition  
**Required review:** Independent scientific and technical/statistical review

---

## P0-SG2-MS4 — Define analysis roles

### Purpose

Create a controlled vocabulary for how future evidence objects may be used. This prevents a single inclusion state from authorizing every analytical use.

### Required work

Define the purpose, entry conditions, restrictions, and permitted outputs for:

```text
PRIMARY_BENCHMARK
SECONDARY_BENCHMARK
CLINICAL_SPECTRUM_TRANSPORTABILITY
TRANSFER_EVALUATION
META_ANALYSIS
SENSITIVITY_ONLY
DESCRIPTIVE_ONLY
EXPLORATORY_ONLY
QUARANTINED
EXCLUDED
```

### Files created

1. `analysis_roles.yaml`
2. `role_assignment_rules.md`

### Acceptance criteria

- each role has explicit entry criteria and prohibited uses;
- roles do not collapse phenotype, technical, QC, or comparability states;
- primary and clinical-spectrum roles remain distinct;
- quarantine is not treated as exclusion or eligibility;
- scientific review passes.

### Risk and review

**Risk class:** Elevated scientific architecture  
**Required review:** Independent scientific review

---

## P0-SG2-MS5 — Define the minimum viable paper and optional extensions

### Purpose

Lock the smallest scientifically complete deliverable so that the project can end coherently even if some secondary evidence classes are sparse, inaccessible, or noncomparable.

### Required work

Define:

- mandatory paper components;
- optional analyses and extensions;
- conditions under which an extension is added or removed;
- minimum evidence needed for a benchmark paper;
- alternative end states such as meta-analytic, descriptive-resource, restricted-scope, or no-go outcomes;
- publication outputs that are required regardless of positive or negative results.

### Files created

1. `minimum_viable_paper.md`
2. `deliverable_boundary.yaml`

### Acceptance criteria

- mandatory and optional outputs are distinguishable;
- negative and restricted outcomes remain publishable scientific end states where justified;
- optional extensions cannot redefine the primary claim;
- no final classifier is required for project success;
- scientific review passes.

### Risk and review

**Risk class:** Elevated scope and deliverable control  
**Required review:** Independent scientific review

---

## P0-SG2-MS6 — Place final classifier development outside current authorization

### Purpose

Prevent the current benchmark project from silently expanding into deployment-oriented classifier development before evidence validity, transportability, and readiness are established.

### Required work

Define:

- activities considered final classifier development;
- activities allowed within the current benchmark;
- evidence and gate requirements for a downstream classifier project;
- conditions requiring a new project charter;
- claims and deliverables explicitly out of scope.

### Files created

1. `downstream_authorization_boundary.md`
2. `out_of_scope.yaml`

### Acceptance criteria

- classifier optimization, deployment, clinical implementation, and prospective validation are clearly outside current authorization;
- exploratory model comparison is distinguished from final classifier development;
- downstream entry conditions are explicit;
- scientific review passes.

### Risk and review

**Risk class:** Elevated project-boundary control  
**Required review:** Independent scientific review and RC authority

---

## SG2 closure package

### Files created at SG closure

1. `project_scope_specification.md`
2. `project_scope_specification.yaml`
3. `sg2_close_report.json`

### SG2 closure criteria

```yaml
all_required_ms_passed: true
eligible_evidence_classes_locked: true
reference_standard_layer_locked: true
clinical_spectrum_layer_locked: true
analysis_roles_locked: true
minimum_viable_paper_locked: true
downstream_classifier_outside_authorization: true
scope_consistent_with_sg1: true
hard_coded_dataset_identity_count: 0
required_independent_reviews_complete: true
```

---

# 8. P0-SG3 — State, Task, Artifact, and Dependency Model

## SG purpose

SG3 implements the core execution contract used by the CLI. It defines what a task is, what an artifact is, how states change, how dependencies are represented, and how upstream changes invalidate downstream work.

Without SG3, the project would remain a narrative checklist rather than an auditable execution system.

## SG principal exit artifacts

```text
02_execution_contract/sg3_state_task_artifact_dependency/
├── task_state_model.yaml
├── task_state_transition_table.csv
├── task_state_model.md
├── evidence_state_model.md
├── dependency_invalidation_model.md
├── execution_contract_core.md
└── sg3_close_report.json

schemas/
├── evidence_state.schema.json
├── task.schema.json
├── artifact.schema.json
└── dependency_edge.schema.json

templates/
├── task.template.yaml
└── artifact.template.yaml

tests/test_vectors/
├── legal_state_transitions.yaml
├── illegal_state_transitions.yaml
├── evidence_state_examples.yaml
└── staleness_propagation_cases.yaml

reports/
├── task_state_validation.json
├── evidence_state_validation.json
├── task_schema_validation.json
├── artifact_schema_validation.json
├── dependency_rule_validation.json
└── dependency_graph_validation.json

manifests/
├── p0_dependency_graph.yaml
└── p0_dependency_graph.dot
```

---

## P0-SG3-MS1 — Implement task states and legal transitions

### Purpose

Create the authoritative task-state vocabulary and reject impossible or unauthorized state changes.

### Required work

Implement the following states:

```text
DRAFT
NOT_READY
READY
RUNNING
BLOCKED
AWAITING_REVIEW
CORRECTION_REQUIRED
PASSED
PASSED_WITH_FLAGS
FAILED
STALE
SUPERSEDED
CANCELLED
```

Define:

- legal transitions;
- transition triggers;
- required roles;
- required artifacts or review events;
- illegal transitions;
- terminal and nonterminal states;
- behavior when dependencies become stale.

### Files created

1. `task_state_model.yaml`
2. `task_state_transition_table.csv`
3. `task_state_model.md`
4. `tests/test_vectors/legal_state_transitions.yaml`
5. `tests/test_vectors/illegal_state_transitions.yaml`
6. `reports/task_state_validation.json`

### Acceptance criteria

```yaml
required_state_count: 13
all_states_documented: true
all_legal_transitions_tested: true
all_illegal_transitions_rejected: true
passed_to_stale_supported: true
passed_to_superseded_supported: true
correction_cycle_supported: true
role_restrictions_enforced: true
```

### Risk and review

**Risk class:** Gate-critical technical architecture  
**Required review:** Independent technical review

---

## P0-SG3-MS2 — Implement the multi-axis evidence-state model

### Purpose

Prevent a single status field from collapsing scientific relevance, access, provenance, lineage, phenotype, technical quality, comparability, analysis role, and workflow state.

### Required work

Define separate state axes:

```yaml
discovery_state:
access_state:
provenance_state:
lineage_state:
metadata_state:
phenotype_state:
technical_state:
qc_state:
comparability_state:
analysis_role:
workflow_state:
```

For each axis, define:

- controlled states;
- null and unknown representation;
- allowed transitions;
- responsible task families;
- prohibited inferences between axes;
- examples of valid composite states.

### Files created

1. `schemas/evidence_state.schema.json`
2. `evidence_state_model.md`
3. `tests/test_vectors/evidence_state_examples.yaml`
4. `reports/evidence_state_validation.json`

### Acceptance criteria

- all required axes exist;
- no axis substitutes for another;
- valid mixed states can be represented;
- unknown, unresolved, quarantined, and excluded conditions are distinct;
- schema accepts all valid examples and rejects malformed examples;
- technical review passes.

### Risk and review

**Risk class:** Elevated scientific-technical architecture  
**Required review:** Independent scientific and technical review

---

## P0-SG3-MS3 — Implement the machine-readable task schema

### Purpose

Define the minimum contract every executable MS must satisfy so the CLI can determine readiness, execute work, validate outputs, assign review, and recover safely.

### Required work

The schema must include:

```yaml
task_id:
title:
phase:
step_group:
scientific_purpose:
depends_on:
consumes:
produces:
invalidates:
input_selector:
preconditions:
operation:
acceptance_criteria:
blocking_conditions:
allowed_flags:
risk_class:
executor_role:
reviewer_role:
approval_role:
retry_policy:
checkpoint_policy:
idempotency_key:
resource_limits:
security_classification:
status:
artifact_version:
```

### Files created

1. `schemas/task.schema.json`
2. `templates/task.template.yaml`
3. `task_contract.md`
4. `tests/fixtures/valid_task_examples.yaml`
5. `tests/fixtures/invalid_task_examples.yaml`
6. `reports/task_schema_validation.json`

### Acceptance criteria

- all minimum fields are represented;
- required versus optional fields are explicit;
- standard, elevated-risk, and gate-critical tasks can be represented;
- dependency, review, retry, checkpoint, and security fields are validated;
- invalid examples fail for the intended reason;
- no task can pass solely on process exit status;
- technical review passes.

### Risk and review

**Risk class:** Gate-critical technical architecture  
**Required review:** Independent technical review

---

## P0-SG3-MS4 — Implement the machine-readable artifact schema

### Purpose

Define how every output is identified, validated, versioned, traced, retained, and consumed.

### Required work

The schema must include:

```yaml
artifact_id:
artifact_type:
schema_version:
producer_task:
consumer_tasks:
format:
required_fields:
source_artifact_hashes:
content_checksum:
provenance_record:
validation_procedure:
retention_rule:
sensitivity_classification:
version:
status:
```

### Files created

1. `schemas/artifact.schema.json`
2. `templates/artifact.template.yaml`
3. `artifact_contract.md`
4. `tests/fixtures/valid_artifact_examples.yaml`
5. `tests/fixtures/invalid_artifact_examples.yaml`
6. `reports/artifact_schema_validation.json`

### Acceptance criteria

- producers and consumers are explicit;
- checksums and provenance are mandatory for lockable artifacts;
- version and status semantics are represented;
- source-artifact hashes support dependency-based invalidation;
- sensitivity and retention classifications are validated;
- technical review passes.

### Risk and review

**Risk class:** Gate-critical technical architecture  
**Required review:** Independent technical review

---

## P0-SG3-MS5 — Implement dependency, invalidation, and staleness rules

### Purpose

Ensure that a corrected or superseded upstream artifact automatically marks affected downstream work stale rather than allowing invalid outputs to remain silently active.

### Required work

Define:

- task-to-task dependencies;
- artifact-to-task consumption edges;
- artifact-to-artifact derivation edges;
- invalidation triggers;
- direct and transitive staleness propagation;
- selective rerun rules;
- stale review and lock behavior;
- handling of nonmaterial changes;
- forbidden blanket reruns where only targeted repair is needed.

### Files created

1. `schemas/dependency_edge.schema.json`
2. `policies/invalidation_policy.yaml`
3. `dependency_invalidation_model.md`
4. `tests/test_vectors/staleness_propagation_cases.yaml`
5. `reports/dependency_rule_validation.json`

### Acceptance criteria

- direct and transitive dependencies are supported;
- supersession can propagate `STALE` status;
- nondependent branches remain valid;
- cycle creation is rejected;
- invalidation events are recorded with cause and source artifact;
- rerun eligibility can be computed;
- technical review passes.

### Risk and review

**Risk class:** Gate-critical technical architecture  
**Required review:** Independent technical review

---

## P0-SG3-MS6 — Validate the dependency graph for cycles and ambiguous ownership

### Purpose

Prove that the Phase 0 DAG is executable and that every task and artifact has an unambiguous owner and consumer relationship.

### Required work

Generate and validate the P0 graph for:

- cycles;
- orphan tasks;
- orphan artifacts;
- multiple unauthorized producers;
- undefined consumers;
- unavailable prerequisites;
- contradictory closure dependencies;
- review or approval deadlocks.

### Files created

1. `manifests/p0_dependency_graph.yaml`
2. `manifests/p0_dependency_graph.dot`
3. `reports/dependency_graph_validation.json`

### Acceptance criteria

```yaml
dependency_graph_cycle_count: 0
orphan_required_task_count: 0
orphan_required_artifact_count: 0
unauthorized_multiple_producer_count: 0
undefined_required_consumer_count: 0
review_deadlock_count: 0
ambiguous_task_ownership_count: 0
```

### Risk and review

**Risk class:** Gate-critical integration  
**Required review:** Independent technical review

---

## SG3 closure package

### Files created at SG closure

1. `execution_contract_core.md`
2. `sg3_close_report.json`

### SG3 closure criteria

```yaml
all_required_ms_passed: true
task_state_model_valid: true
evidence_state_schema_valid: true
task_schema_valid: true
artifact_schema_valid: true
dependency_invalidation_rules_valid: true
dependency_graph_cycle_count: 0
ambiguous_task_ownership_count: 0
required_independent_reviews_complete: true
```

---

# 9. P0-SG4 — Registry, Capability, and Manifest Architecture

## SG purpose

SG4 defines the contracts used later to register evidence, describe input capabilities, select appropriate adapters, generate execution manifests, and trace results back to sources.

The SG ensures that the workflow remains dataset-agnostic while still understanding data structure and analytical capability.

## SG principal exit artifacts

```text
02_execution_contract/sg4_registry_capability_manifest/
├── evidence_registry_contract.md
├── capability_adapter_architecture.md
├── selector_execution_manifest_contract.md
├── result_provenance_contract.md
├── artifact_lifecycle_contract.md
├── registry_manifest_architecture.md
└── sg4_close_report.json

schemas/
├── evidence_registry.schema.json
├── capability_descriptor.schema.json
├── adapter_requirement.schema.json
├── registry_selector.schema.json
├── execution_manifest.schema.json
├── result_manifest.schema.json
├── provenance_record.schema.json
└── artifact_lifecycle_fields.schema.json

templates/
├── evidence_registry_record.template.yaml
├── capability_descriptor.template.yaml
├── execution_manifest.template.yaml
├── result_manifest.template.yaml
└── provenance_record.template.yaml

policies/
├── version_checksum_retention.yaml
└── sensitivity_classification.yaml
```

---

## P0-SG4-MS1 — Define the evidence-registry schema

### Purpose

Define the future registry record without populating it with real evidence. The registry must represent provenance and scientific states without treating registration as analytical approval.

### Required work

The schema must support:

- stable evidence-record identity;
- source and publication provenance;
- access and reuse state;
- human-subject and ethics information;
- phenotype evidence summary;
- specimen, modality, platform, and input structure;
- metadata availability;
- lineage links;
- multi-axis evidence states;
- analysis role;
- version and status.

### Files created

1. `schemas/evidence_registry.schema.json`
2. `templates/evidence_registry_record.template.yaml`
3. `evidence_registry_contract.md`
4. `reports/evidence_registry_schema_validation.json`

### Acceptance criteria

- registration does not imply analytical eligibility;
- multi-axis states are referenced from SG3;
- source traceability and lineage links are supported;
- access and licensing states are represented separately;
- schema validates synthetic examples;
- scientific and technical review pass.

### Risk and review

**Risk class:** Elevated scientific-technical architecture  
**Required review:** Independent scientific and technical review

---

## P0-SG4-MS2 — Define capability-based input descriptors and adapter requirements

### Purpose

Allow the CLI to choose processing logic by declared data capability rather than by hard-coded evidence identity.

### Required work

Define fields for:

```yaml
modality:
measurement_level:
specimen_class:
input_representation:
feature_namespace:
repeated_measures:
phenotype_resolution:
raw_or_processed:
required_adapter_capabilities:
```

Also define:

- adapter input requirements;
- adapter output promises;
- unsupported capability combinations;
- capability negotiation and failure behavior;
- version compatibility.

### Files created

1. `schemas/capability_descriptor.schema.json`
2. `schemas/adapter_requirement.schema.json`
3. `templates/capability_descriptor.template.yaml`
4. `capability_adapter_architecture.md`
5. `reports/capability_schema_validation.json`

### Acceptance criteria

- adapter selection can occur without evidence identity checks;
- modality, specimen, representation, and measurement level remain separate;
- unsupported combinations fail explicitly;
- capability descriptions support later canonicalization planning;
- technical review passes.

### Risk and review

**Risk class:** Elevated technical architecture  
**Required review:** Independent technical review

---

## P0-SG4-MS3 — Define registry selectors and execution-manifest generation

### Purpose

Specify how future tasks select eligible evidence objects and turn the selection into a frozen, reproducible execution manifest.

### Required work

Define:

- selectors over registry state axes and capabilities;
- inclusion and exclusion filters;
- deterministic ordering;
- empty-selection behavior;
- selection snapshot and hash;
- task, input, adapter, resource, and output bindings;
- distinction between registry query and locked execution manifest.

### Files created

1. `schemas/registry_selector.schema.json`
2. `schemas/execution_manifest.schema.json`
3. `templates/execution_manifest.template.yaml`
4. `selector_execution_manifest_contract.md`
5. `reports/execution_manifest_schema_validation.json`

### Acceptance criteria

- selectors operate on state and capability, not hard-coded identities;
- identical registry snapshot and selector produce identical manifest content;
- empty selections produce a controlled outcome;
- execution manifests preserve selected record IDs and source versions;
- technical review passes.

### Risk and review

**Risk class:** Gate-critical technical architecture  
**Required review:** Independent technical review

---

## P0-SG4-MS4 — Define result manifests and source-to-result provenance

### Purpose

Guarantee that every later result can be traced to the exact inputs, contracts, code/configuration versions, transformations, and producing task.

### Required work

Define:

- result artifact inventory;
- producer task and execution manifest reference;
- input artifact hashes;
- transformation chain;
- code, configuration, and environment references;
- result checksums;
- warnings, failures, and protocol deviations;
- publication-facing result references;
- reproducibility status.

### Files created

1. `schemas/result_manifest.schema.json`
2. `schemas/provenance_record.schema.json`
3. `templates/result_manifest.template.yaml`
4. `templates/provenance_record.template.yaml`
5. `result_provenance_contract.md`
6. `reports/result_manifest_schema_validation.json`

### Acceptance criteria

- every result can be traced to exact source and intermediate artifacts;
- transformation and environment references are required;
- warnings and partial failures cannot be omitted;
- result manifests can support later claim-evidence linking;
- technical review passes.

### Risk and review

**Risk class:** Gate-critical provenance architecture  
**Required review:** Independent technical review

---

## P0-SG4-MS5 — Define version, checksum, retention, and sensitivity fields

### Purpose

Standardize artifact lifecycle and governance fields across registry records, manifests, contracts, reports, and results.

### Required work

Define:

- versioning convention;
- content checksum algorithm and scope;
- source-artifact hash recording;
- retention classes;
- archival and deletion behavior;
- sensitivity classifications;
- restricted-data metadata behavior;
- redaction and public-release rules;
- lock and supersession linkage.

### Files created

1. `schemas/artifact_lifecycle_fields.schema.json`
2. `policies/version_checksum_retention.yaml`
3. `policies/sensitivity_classification.yaml`
4. `artifact_lifecycle_contract.md`
5. `reports/artifact_lifecycle_validation.json`

### Acceptance criteria

- version, checksum, retention, and sensitivity fields are reusable across artifact types;
- locked and superseded records remain traceable;
- restricted-data metadata cannot leak restricted content;
- public-release behavior is explicit;
- technical and governance review pass.

### Risk and review

**Risk class:** Elevated technical-governance architecture  
**Required review:** Independent technical and governance review

---

## SG4 closure package

### Files created at SG closure

1. `registry_manifest_architecture.md`
2. `sg4_close_report.json`

### SG4 closure criteria

```yaml
all_required_ms_passed: true
evidence_registry_schema_valid: true
capability_descriptor_schema_valid: true
adapter_requirement_schema_valid: true
registry_selector_schema_valid: true
execution_manifest_schema_valid: true
result_manifest_schema_valid: true
provenance_schema_valid: true
artifact_lifecycle_fields_valid: true
hard_coded_dataset_identity_count: 0
required_independent_reviews_complete: true
```

---

# 10. P0-SG5 — Review, Lock, Change, and Recovery Control

## SG purpose

SG5 defines who may execute, validate, review, approve, correct, lock, supersede, and recover work. Its purpose is to prevent self-approval, silent post-lock edits, undefined repair paths, and unsafe handling of restricted evidence.

## SG principal exit artifacts

```text
03_governance/sg5_review_lock_change_recovery/
├── roles_authority.md
├── review_path_contract.md
├── versioned_lock_supersession.md
├── change_control.md
├── recovery_retry_contract.md
├── data_governance.md
├── governance_recovery_contract.md
└── sg5_close_report.json

policies/
├── roles_authority.yaml
├── review_paths.yaml
├── versioned_lock_supersession.yaml
├── change_control.yaml
├── recovery_retry.yaml
└── access_license_privacy.yaml

schemas/
├── review_packet.schema.json
├── review_record.schema.json
├── lock_record.schema.json
├── supersession_record.schema.json
├── change_request.schema.json
├── failure_record.schema.json
├── checkpoint_record.schema.json
├── access_record.schema.json
└── license_record.schema.json

templates/
├── reviewer_assignment.template.yaml
├── review_packet.template.yaml
├── change_request.template.yaml
├── failure_record.template.yaml
└── checkpoint_record.template.yaml

security/
└── restricted_data_handling.md
```

---

## P0-SG5-MS1 — Define executor, reviewer, validator, and RC-authority roles

### Purpose

Separate operational responsibility from independent judgment and formal authorization.

### Required work

Define at minimum:

- executor;
- automated validator;
- scientific reviewer;
- technical/statistical reviewer;
- governance/security reviewer where relevant;
- RC authority;
- role qualification requirements;
- prohibited role combinations;
- delegation and absence behavior;
- conflict-of-interest and identity-separation rules.

### Files created

1. `policies/roles_authority.yaml`
2. `roles_authority.md`
3. `templates/reviewer_assignment.template.yaml`
4. `reports/roles_authority_validation.json`

### Acceptance criteria

- every required task risk class maps to required roles;
- elevated and gate-critical approval cannot be self-approved;
- RC authority is distinct and named by role;
- absent or conflicted reviewers have a defined replacement path;
- no task has ambiguous ownership;
- governance review passes.

### Risk and review

**Risk class:** Gate-critical governance architecture  
**Required review:** Independent governance and project-authority review

---

## P0-SG5-MS2 — Define standard, elevated-risk, and gate-critical review paths

### Purpose

Apply review intensity according to scientific and operational risk rather than forcing every task through the same bureaucracy.

### Required work

Define review paths:

```text
STANDARD
Execute → automated validation → PASSED

ELEVATED
Execute → automated validation → independent review
→ PASSED / PASSED_WITH_FLAGS / CORRECTION_REQUIRED

GATE_CRITICAL
Execute
→ independent scientific review
→ independent technical/statistical review
→ formal authorization
```

Also define:

- review packet contents;
- review questions;
- allowed verdicts;
- correction and re-review cycle;
- flag recording;
- reviewer independence;
- review deadlines as operational metadata, not scientific acceptance substitutes.

### Files created

1. `policies/review_paths.yaml`
2. `schemas/review_packet.schema.json`
3. `schemas/review_record.schema.json`
4. `templates/review_packet.template.yaml`
5. `review_path_contract.md`
6. `tests/test_vectors/review_path_cases.yaml`
7. `reports/review_path_validation.json`

### Acceptance criteria

- each risk class has one defined path;
- all review verdicts map to legal task transitions;
- correction-required tasks return to a rerunnable state;
- reviewer identity is recorded;
- persuasive executor narrative cannot substitute for criteria-based review;
- governance review passes.

### Risk and review

**Risk class:** Gate-critical governance architecture  
**Required review:** Independent governance and technical review

---

## P0-SG5-MS3 — Define versioned locking and supersession

### Purpose

Make scientific locks correctable without permitting silent in-place edits.

### Required work

Define:

- lock eligibility;
- lock record contents;
- immutable fields after lock;
- supersession trigger;
- replacement-version process;
- relationship between old and new versions;
- downstream staleness propagation;
- archive and visibility behavior;
- prohibition on deletion of superseded gate-critical artifacts.

### Files created

1. `policies/versioned_lock_supersession.yaml`
2. `schemas/lock_record.schema.json`
3. `schemas/supersession_record.schema.json`
4. `versioned_lock_supersession.md`
5. `tests/test_vectors/lock_supersession_cases.yaml`
6. `reports/lock_supersession_validation.json`

### Acceptance criteria

- locked artifacts cannot be edited in place;
- every replacement records its predecessor;
- supersession can trigger targeted staleness;
- old versions remain auditable;
- unauthorized unlock operations fail;
- governance and technical review pass.

### Risk and review

**Risk class:** Gate-critical governance and technical architecture  
**Required review:** Independent governance and technical review

---

## P0-SG5-MS4 — Define change-request classes and impact assessment

### Purpose

Provide a controlled path for corrections and changes while distinguishing harmless clerical edits from material scientific or protocol changes.

### Required work

Implement classes:

```text
CLERICAL
NONMATERIAL
MATERIAL
PROTOCOL_DEVIATION
SECURITY_ACCESS
```

Each change request must record:

- trigger;
- affected artifacts and tasks;
- rationale;
- scientific impact;
- computational impact;
- security/access impact;
- required reviews;
- required reruns;
- replacement versions;
- closure decision.

### Files created

1. `schemas/change_request.schema.json`
2. `policies/change_control.yaml`
3. `templates/change_request.template.yaml`
4. `change_control.md`
5. `change_impact_matrix.csv`
6. `tests/test_vectors/change_request_cases.yaml`
7. `reports/change_control_validation.json`

### Acceptance criteria

- all change classes are distinguishable;
- material changes cannot be self-approved;
- required reruns derive from dependency impact;
- protocol deviations remain visible in later result manifests;
- security/access changes trigger the correct review path;
- governance review passes.

### Risk and review

**Risk class:** Gate-critical governance architecture  
**Required review:** Independent governance, scientific, and technical review

---

## P0-SG5-MS5 — Define retries, checkpoints, idempotency, rollback, and partial-failure behavior

### Purpose

Ensure that the workflow can recover from operational failure without duplicating work, corrupting state, or treating partial output as valid.

### Required work

Define:

- retryable and nonretryable errors;
- maximum automated retry count;
- checkpoint boundaries;
- checkpoint validation;
- idempotency keys;
- rollback behavior;
- partial-output quarantine;
- checksum mismatch response;
- network interruption response;
- resource exhaustion response;
- restricted-data unavailability response;
- partial continuation conditions;
- failure escalation.

### Files created

1. `policies/recovery_retry.yaml`
2. `schemas/failure_record.schema.json`
3. `schemas/checkpoint_record.schema.json`
4. `templates/failure_record.template.yaml`
5. `templates/checkpoint_record.template.yaml`
6. `recovery_retry_contract.md`
7. `tests/test_vectors/recovery_cases.yaml`
8. `reports/recovery_policy_validation.json`

### Acceptance criteria

- retry behavior is deterministic and bounded;
- partial outputs cannot be mistaken for valid artifacts;
- idempotent reruns do not duplicate side effects;
- checkpoint corruption is detectable;
- nonretryable failures escalate to `BLOCKED` or `FAILED` correctly;
- technical review passes.

### Risk and review

**Risk class:** Gate-critical operational architecture  
**Required review:** Independent technical review

---

## P0-SG5-MS6 — Define access, licensing, privacy, and restricted-data controls

### Purpose

Ensure that later evidence processing respects legal, ethical, privacy, and access constraints without embedding restricted content in public artifacts or logs.

### Required work

Define:

- access-state vocabulary;
- licensing and reuse fields;
- human-subject and privacy classifications;
- restricted-data storage boundaries;
- credential and token handling;
- permitted log content;
- redaction rules;
- public-release boundaries;
- access revocation response;
- restricted-data unavailability behavior;
- audit logging requirements.

### Files created

1. `policies/access_license_privacy.yaml`
2. `schemas/access_record.schema.json`
3. `schemas/license_record.schema.json`
4. `data_governance.md`
5. `security/restricted_data_handling.md`
6. `tests/test_vectors/access_governance_cases.yaml`
7. `reports/access_governance_validation.json`

### Acceptance criteria

- access, licensing, privacy, and sensitivity are separate but linked concepts;
- restricted content cannot enter public logs or manifests;
- access revocation and unavailability have defined effects;
- credentials are never stored in project artifacts;
- later release instructions can describe access without redistributing restricted material;
- governance/security review passes.

### Risk and review

**Risk class:** Gate-critical governance and security architecture  
**Required review:** Independent governance/security review

---

## SG5 closure package

### Files created at SG closure

1. `governance_recovery_contract.md`
2. `sg5_close_report.json`

### SG5 closure criteria

```yaml
all_required_ms_passed: true
roles_authority_policy_valid: true
review_paths_valid: true
versioned_lock_policy_valid: true
change_control_valid: true
recovery_policy_valid: true
access_governance_valid: true
self_approval_path_count: 0
undefined_gate_authority_count: 0
unbounded_retry_policy_count: 0
required_independent_reviews_complete: true
```

---

# 11. P0-SG6 — Synthetic Lifecycle Pilot

## SG purpose

SG6 proves that the Phase 0 architecture works in practice. It does not merely validate schemas in isolation; it executes synthetic task chains that exercise the same lifecycle later used for real scientific work.

A successful pilot must demonstrate:

- standard execution and validation;
- independent review;
- correction and re-review;
- lock and supersession;
- dependency-based staleness;
- partial failure and recovery;
- idempotent rerun;
- machine-evaluable RC verdicts;
- minimum CLI command support.

## Synthetic-only rule

Synthetic fixtures must use generic identifiers such as:

```text
SYN-EVID-001
SYN-TASK-001
SYN-ART-001
```

They must not copy real accessions, cohort names, subject identifiers, or restricted metadata.

## SG principal exit artifacts

```text
04_synthetic_pilot/sg6_synthetic_lifecycle/
├── synthetic_lifecycle_plan.yaml
├── synthetic_lifecycle_report.md
├── synthetic_lifecycle_report.json
├── cli_command_reference.md
└── sg6_close_report.json

04_synthetic_pilot/sg6_synthetic_lifecycle/fixtures/
├── standard_task_chain.yaml
├── elevated_review_task_chain.yaml
├── supersession_task_chain.yaml
├── partial_failure_task_chain.yaml
├── synthetic_rc_contract.yaml
└── synthetic_evidence_objects.yaml

04_synthetic_pilot/sg6_synthetic_lifecycle/runs/
├── ms1_standard_task_events.jsonl
├── ms2_review_correction_events.jsonl
├── ms3_supersession_events.jsonl
├── ms4_recovery_events.jsonl
├── ms5_rc_gate_events.jsonl
└── ms6_cli_events.jsonl

04_synthetic_pilot/sg6_synthetic_lifecycle/reports/
├── ms1_standard_task_report.json
├── ms2_review_correction_report.json
├── ms3_supersession_staleness_report.json
├── ms4_partial_failure_recovery_report.json
├── ms5_synthetic_rc_report.json
└── ms6_cli_validation_report.json
```

---

## P0-SG6-MS1 — Execute a synthetic task from READY through validation and PASS

### Purpose

Demonstrate the basic standard-risk task lifecycle and prove that successful execution alone cannot bypass artifact validation.

### Required work

Execute a synthetic task through:

```text
NOT_READY
→ READY
→ RUNNING
→ automated validation
→ PASSED
```

Also test one malformed output that must fail validation before a corrected rerun passes.

### Files created

1. `fixtures/standard_task_chain.yaml`
2. `runs/ms1_standard_task_events.jsonl`
3. `reports/ms1_standard_task_report.json`
4. synthetic output artifacts referenced in the run manifest.

### Acceptance criteria

- legal state sequence is preserved;
- malformed output does not pass;
- corrected valid output passes;
- checksums and provenance are recorded;
- rerun is deterministic;
- no manual override is used.

### Risk and review

**Risk class:** Elevated integration test  
**Required review:** Independent technical review

---

## P0-SG6-MS2 — Execute an elevated-risk task through review, correction, and re-review

### Purpose

Demonstrate independent review and the correction cycle for a scientifically consequential task.

### Required work

Execute:

```text
READY
→ RUNNING
→ AWAITING_REVIEW
→ CORRECTION_REQUIRED
→ READY
→ RUNNING
→ AWAITING_REVIEW
→ PASSED or PASSED_WITH_FLAGS
```

The reviewer must be distinct from the executor. The first submission must contain a controlled defect that the review criteria are expected to detect.

### Files created

1. `fixtures/elevated_review_task_chain.yaml`
2. generated `review_packet.yaml`
3. generated `review_record_initial.yaml`
4. generated `correction_record.yaml`
5. generated `review_record_final.yaml`
6. `runs/ms2_review_correction_events.jsonl`
7. `reports/ms2_review_correction_report.json`

### Acceptance criteria

- executor and reviewer identities differ;
- controlled defect is detected;
- correction-required transition occurs;
- replacement output has a new version;
- re-review is completed;
- final verdict is criteria-based and recorded.

### Risk and review

**Risk class:** Gate-critical lifecycle test  
**Required review:** Independent scientific and technical review

---

## P0-SG6-MS3 — Supersede a locked artifact and verify downstream staleness propagation

### Purpose

Prove that a corrected locked artifact can be replaced transparently and that only dependent outputs become stale.

### Required work

Execute a synthetic chain:

```text
synthetic_artifact_v1 LOCKED
→ change request opened
→ impact classified MATERIAL
→ synthetic_artifact_v2 produced and reviewed
→ v1 SUPERSEDED
→ dependent artifacts STALE
→ unrelated artifacts remain valid
```

### Files created

1. `fixtures/supersession_task_chain.yaml`
2. generated `change_request.yaml`
3. generated `lock_record_v1.yaml`
4. generated `supersession_record.yaml`
5. generated `invalidation_manifest.yaml`
6. `runs/ms3_supersession_events.jsonl`
7. `reports/ms3_supersession_staleness_report.json`

### Acceptance criteria

- locked v1 remains immutable;
- v2 references v1 and the approved change request;
- all dependent artifacts become stale;
- unrelated branches do not become stale;
- rerun queue is generated for affected tasks;
- staleness cause is traceable.

### Risk and review

**Risk class:** Gate-critical lifecycle test  
**Required review:** Independent technical and governance review

---

## P0-SG6-MS4 — Simulate partial failure, retry, checkpoint recovery, and idempotent rerun

### Purpose

Prove that operational failure can be recovered without duplicated outputs, corrupted state, or silent loss of failed objects.

### Required work

Simulate at least:

- one retryable network-like interruption;
- one nonretryable validation failure;
- one checkpointed task resume;
- one partial-object failure with quarantine;
- one resource-exhaustion condition;
- one repeated identical rerun.

### Files created

1. `fixtures/partial_failure_task_chain.yaml`
2. generated `checkpoint_record.yaml`
3. generated `failure_records.jsonl`
4. generated `partial_output_quarantine_manifest.yaml`
5. generated `retry_manifest.yaml`
6. `runs/ms4_recovery_events.jsonl`
7. `reports/ms4_partial_failure_recovery_report.json`

### Acceptance criteria

- retryable and nonretryable failures are distinguished;
- checkpoint resume continues from a validated boundary;
- partial outputs are quarantined;
- idempotent rerun produces no duplicate side effects;
- resource failure follows the locked policy;
- final task state is correct for each scenario.

### Risk and review

**Risk class:** Gate-critical lifecycle test  
**Required review:** Independent technical review

---

## P0-SG6-MS5 — Run a synthetic RC gate and verify machine-evaluable verdict behavior

### Purpose

Demonstrate that an RC verdict is derived from required artifacts, criteria, flags, blocking conditions, staleness, and review requirements rather than from narrative judgment alone.

### Required work

Test at least these verdict scenarios:

```text
PASS
PASS_WITH_FLAGS
FAIL_INCOMPLETE_EXECUTION
FAIL_BLOCKING_VALIDITY
FAIL_INTEGRATION
STALE
```

### Files created

1. `fixtures/synthetic_rc_contract.yaml`
2. generated `synthetic_rc_evidence_manifest.yaml`
3. generated `synthetic_rc_evaluation.json`
4. generated `synthetic_rc_verdict.yaml`
5. `runs/ms5_rc_gate_events.jsonl`
6. `reports/ms5_synthetic_rc_report.json`

### Acceptance criteria

- each tested scenario returns the expected verdict;
- stale required artifacts prevent PASS;
- allowed flags do not override blocking conditions;
- missing required review prevents authorization;
- verdict evidence is machine-readable and auditable.

### Risk and review

**Risk class:** Gate-critical gate-system test  
**Required review:** Independent technical and RC-authority review

---

## P0-SG6-MS6 — Validate the minimum CLI command surface

### Purpose

Verify that the CLI exposes enough commands to inspect, execute, validate, review, repair, gate, lock, invalidate, resume, and explain workflow behavior.

### Required command surface

```text
workflow status
workflow ready
workflow graph
workflow run <task_id>
workflow validate <task_id|artifact_id>
workflow review <task_id>
workflow correct <task_id>
workflow rc-check <rc_id>
workflow rc-verdict <rc_id>
workflow lock <artifact_id|rc_id>
workflow change-request create
workflow change-request assess <change_id>
workflow invalidate --from <artifact_id>
workflow resume <task_id>
workflow explain-block <task_id|rc_id>
```

### Files created

1. `tests/test_vectors/cli_command_matrix.yaml`
2. `runs/ms6_cli_events.jsonl`
3. `reports/ms6_cli_validation_report.json`
4. `cli_command_reference.md`

### Acceptance criteria

- every required operation has a working command or documented equivalent;
- invalid identifiers and unauthorized actions fail safely;
- command output is both human-readable and machine-readable where needed;
- `explain-block` identifies the actual blocking dependency or criterion;
- CLI validation passes in a clean test environment.

### Risk and review

**Risk class:** Gate-critical technical integration  
**Required review:** Independent technical review

---

## SG6 closure package

### Files created at SG closure

1. `synthetic_lifecycle_plan.yaml`
2. `synthetic_lifecycle_report.md`
3. `synthetic_lifecycle_report.json`
4. `sg6_close_report.json`

### SG6 closure criteria

```yaml
all_required_ms_passed: true
standard_task_lifecycle_passed: true
invalid_output_blocked: true
review_correction_cycle_passed: true
supersession_staleness_test_passed: true
partial_failure_recovery_test_passed: true
idempotent_rerun_passed: true
synthetic_rc_verdict_tests_passed: true
minimum_cli_command_surface_passed: true
real_evidence_object_count: 0
required_independent_reviews_complete: true
```

---

# 12. Phase 0 integration and close condition

P0 closes only when all six SGs are closed and all required schemas, policies, and synthetic lifecycle tests pass.

## Phase 0 close files

```text
reports/phase_0_integration_report.md
reports/phase_0_integration_report.json
manifests/phase_0_final_artifact_manifest.yaml
manifests/phase_0_final_dependency_snapshot.yaml
```

## Phase 0 close criteria

```yaml
sg1_closed: true
sg2_closed: true
sg3_closed: true
sg4_closed: true
sg5_closed: true
sg6_closed: true
all_required_artifacts_present: true
all_required_artifacts_schema_valid: true
all_required_reviews_complete: true
stale_required_artifact_count: 0
superseded_artifact_without_replacement_count: 0
hard_coded_dataset_identity_count: 0
real_evidence_processing_count: 0
integration_conflict_count: 0
```

A closed Phase 0 does not automatically authorize Phase 1. RC0 must still pass.

---

# 13. RC0 — Project Contract and Execution-System Gate

## RC0 purpose

RC0 integrates the scientific contract and execution architecture. It authorizes real evidence discovery and registry work only if the project target is locked and the control system has been proven with synthetic objects.

## RC0 required artifacts

1. Scientific charter
2. Target-use specification
3. Project-scope specification
4. Task-state model
5. Evidence-state model
6. Task schema
7. Artifact schema
8. Registry and manifest schemas
9. Dependency and invalidation graph
10. Review and authority policy
11. Versioned-lock and change-control policy
12. Recovery policy
13. Access, licensing, privacy, and restricted-data policy
14. Synthetic lifecycle report
15. Phase 0 integration report

## RC0 files created

```text
RC0/
├── rc0_contract.yaml
├── rc0_required_artifact_manifest.yaml
├── rc0_staleness_report.json
├── rc0_automated_evaluation.json
├── rc0_scientific_review.md
├── rc0_technical_review.md
├── rc0_governance_review.md
├── rc0_review_packet.md
├── rc0_verdict.yaml
├── rc0_lock_record.yaml
└── rc0_handoff_to_p1.md
```

### Purpose of each RC0 file

| File | Purpose |
|---|---|
| `rc0_contract.yaml` | Authoritative gate definition, criteria, allowed flags, blocking conditions, review requirements, authority, and authorized next section. |
| `rc0_required_artifact_manifest.yaml` | Exact versions and checksums of all artifacts evaluated by RC0. |
| `rc0_staleness_report.json` | Confirms that no required artifact is stale or improperly superseded. |
| `rc0_automated_evaluation.json` | Machine-evaluable criterion results and blocking-condition checks. |
| `rc0_scientific_review.md` | Independent review of target use, estimand, scope, and scientific consistency. |
| `rc0_technical_review.md` | Independent review of schemas, dependencies, tests, recovery, and CLI behavior. |
| `rc0_governance_review.md` | Independent review of authority, locks, change control, access, and privacy. |
| `rc0_review_packet.md` | Consolidated review evidence without replacing the machine-readable source artifacts. |
| `rc0_verdict.yaml` | Formal verdict, flags, blocking findings, authority identity, and authorized next work. |
| `rc0_lock_record.yaml` | Lock record for the approved Phase 0 contract; created only for PASS or accepted PASS_WITH_FLAGS. |
| `rc0_handoff_to_p1.md` | Defines what Phase 1 may begin, what remains prohibited, and which locked contracts it must consume. |

## RC0 machine-evaluable criteria

```yaml
required_artifact_validation_rate: 1.00
dependency_graph_cycle_count: 0
illegal_state_transition_tests_passed: true
synthetic_review_correction_cycle_passed: true
supersession_staleness_test_passed: true
partial_failure_recovery_test_passed: true
hard_coded_dataset_identity_count: 0
target_use_locked: true
primary_estimand_locked: true
```

## Additional integration criteria

```yaml
required_review_completion_rate: 1.00
stale_required_artifact_count: 0
undefined_artifact_consumer_count: 0
ambiguous_task_ownership_count: 0
self_approval_path_count: 0
unbounded_retry_policy_count: 0
real_evidence_processing_count: 0
scientific_scope_consistency_passed: true
execution_contract_consistency_passed: true
governance_contract_consistency_passed: true
```

## RC0 blocking conditions

- ambiguous task ownership;
- undefined artifact consumers;
- unvalidated task or artifact schema;
- inability to propagate staleness;
- no independent approval path for gate-critical tasks;
- scientific target remains materially ambiguous;
- primary estimand is not lockable;
- synthetic lifecycle cannot complete correction, supersession, or recovery;
- real evidence processing occurred before authorization;
- dataset identities were hard-coded into the master workflow;
- access or privacy controls are insufficient for the planned evidence classes.

## RC0 allowed verdicts

```text
PASS
PASS_WITH_FLAGS
FAIL_INCOMPLETE_EXECUTION
FAIL_BLOCKING_VALIDITY
FAIL_INTEGRATION
STALE
SUPERSEDED
```

`INSUFFICIENT_EVIDENCE` is generally not an RC0 verdict because real evidence has not yet been evaluated. It may be recorded only if the scientific target itself is not coherent enough to support a discoverable evidence question.

## Authorization rule

```text
RC0 PASS
or
RC0 PASS_WITH_FLAGS with explicit accepted limitations
→ authorize P1 evidence discovery, screening, registry, and lineage work

Any RC0 failure verdict
→ prohibit real evidence execution
→ create correction tasks
→ rerun affected Phase 0 branches
→ re-evaluate RC0
```

---

# 14. Phase 0 task-to-file index

This index provides a compact operational reference.

| Task | Principal files |
|---|---|
| P0-SG1-MS1 | `target_population.md`, `target_population.yaml` |
| P0-SG1-MS2 | `sampling_context.md`, `sampling_context.yaml` |
| P0-SG1-MS3 | `triage_decision_specification.md`, `triage_decision_specification.yaml` |
| P0-SG1-MS4 | `clinical_error_consequence_matrix.csv`, `error_and_abstention_policy.md` |
| P0-SG1-MS5 | `primary_contrast.yaml`, `primary_estimand.yaml`, `estimand_rationale.md` |
| P0-SG1-MS6 | `secondary_questions.yaml`, `prohibited_claims.md` |
| P0-SG2-MS1 | `eligible_evidence_classes.yaml`, `scientific_scope_rationale.md` |
| P0-SG2-MS2 | `reference_standard_layer.yaml`, `reference_standard_layer.md` |
| P0-SG2-MS3 | `clinical_spectrum_layer.yaml`, `clinical_spectrum_layer.md` |
| P0-SG2-MS4 | `analysis_roles.yaml`, `role_assignment_rules.md` |
| P0-SG2-MS5 | `minimum_viable_paper.md`, `deliverable_boundary.yaml` |
| P0-SG2-MS6 | `downstream_authorization_boundary.md`, `out_of_scope.yaml` |
| P0-SG3-MS1 | `task_state_model.yaml`, transition table, state test vectors, validation report |
| P0-SG3-MS2 | `evidence_state.schema.json`, model document, examples, validation report |
| P0-SG3-MS3 | `task.schema.json`, task template, examples, validation report |
| P0-SG3-MS4 | `artifact.schema.json`, artifact template, examples, validation report |
| P0-SG3-MS5 | dependency-edge schema, invalidation policy, propagation tests, validation report |
| P0-SG3-MS6 | P0 dependency graph, DOT rendering, graph-validation report |
| P0-SG4-MS1 | evidence-registry schema, template, contract, validation report |
| P0-SG4-MS2 | capability and adapter schemas, template, architecture document |
| P0-SG4-MS3 | selector schema, execution-manifest schema, template, validation report |
| P0-SG4-MS4 | result-manifest and provenance schemas, templates, contract |
| P0-SG4-MS5 | lifecycle schema, version/checksum/retention and sensitivity policies |
| P0-SG5-MS1 | roles policy, authority document, reviewer-assignment template |
| P0-SG5-MS2 | review-path policy, review schemas/template, review-path tests |
| P0-SG5-MS3 | lock and supersession policy/schemas, test cases, validation report |
| P0-SG5-MS4 | change-request schema/template, control policy, impact matrix |
| P0-SG5-MS5 | recovery policy, failure/checkpoint schemas/templates, recovery tests |
| P0-SG5-MS6 | access/privacy policy, access/license schemas, restricted-data guide |
| P0-SG6-MS1 | standard synthetic fixture, event log, standard-task report |
| P0-SG6-MS2 | elevated-review fixture, review/correction records, event log, report |
| P0-SG6-MS3 | supersession fixture, change/lock/invalidation records, event log, report |
| P0-SG6-MS4 | failure fixture, checkpoints, failure/quarantine/retry records, report |
| P0-SG6-MS5 | synthetic RC contract, evidence manifest, evaluation, verdict, report |
| P0-SG6-MS6 | CLI command matrix, event log, validation report, command reference |

---

# 15. Definition of done

Phase 0 is complete only when all of the following are true:

1. The target population, sampling context, intended decision, error consequences, primary contrast, and primary estimand are locked.
2. The reference-standard and clinical-spectrum layers are separate and operationally defined.
3. The project scope and minimum viable paper are locked.
4. Final classifier development remains outside current authorization.
5. Task, artifact, evidence-state, registry, capability, selector, manifest, provenance, review, lock, change, failure, checkpoint, access, and licensing schemas validate.
6. The dependency graph has no cycles or ambiguous ownership.
7. Gate-critical work cannot be self-approved.
8. Locked artifacts cannot be edited in place.
9. Supersession propagates targeted staleness.
10. Partial failure, checkpoint recovery, and idempotent rerun work.
11. The synthetic RC gate returns correct verdicts.
12. The minimum CLI command surface works.
13. No real evidence has been processed.
14. No evidence identity is hard-coded into the master workflow.
15. RC0 passes or passes with explicitly accepted flags.

---

# 16. Current and next step

## Current phase

```text
P0 — Project Definition and Executable Architecture
```

## First executable task

```text
P0-SG3-MS1 — Implement the task-state vocabulary and legal transition table.
```

This task is first because every later task, review, correction, lock, and gate depends on a valid state model.

## Immediate next tasks

```text
P0-SG3-MS3 — Implement the task schema.
P0-SG3-MS4 — Implement the artifact schema.
P0-SG3-MS5 — Implement dependency, invalidation, and staleness rules.
P0-SG5-MS1 — Define roles and authority.
P0-SG5-MS3 — Define versioned locking and supersession.
```

The scientific-definition tasks in SG1 may begin in parallel, but their final outputs must be created, reviewed, versioned, and locked under the contracts produced by SG3 and SG5.

---

# 17. Bottom line

Phase 0 is not a preliminary literature-review stage. It is the project's **scientific constitution and execution-system acceptance test**.

Its output must make four things impossible:

1. changing the primary question after seeing evidence;
2. treating a file's existence as proof that a task passed;
3. silently retaining downstream results after an upstream correction;
4. processing real evidence before ownership, review, recovery, privacy, and gate behavior have been proven.

Only after RC0 verifies the complete scientific and operational contract should Phase 1 begin.


---

# 18. Wave A executable-control clarification

## Status of this clarification

**Adopted implementation clarification - 2026-07-21**

This section supplements sections 5, 8, 10, and 16. It does not authorize evidence discovery or biological analysis. When an earlier file list omits an executable enforcement artifact required to satisfy an acceptance criterion, this clarification controls the implementation.

## Wave A purpose

Wave A builds the minimum control plane. It defines what work exists, whether it is ready, who may execute or approve it, what constitutes a valid output, how failure is handled, how upstream change invalidates downstream work, and how accepted artifacts are locked and replaced.

Wave A consists of:

```text
P0-SG3-MS1  Task states and legal transitions
P0-SG3-MS3  Task schema
P0-SG3-MS4  Artifact schema
P0-SG3-MS5  Dependency, invalidation, and staleness rules
P0-SG5-MS1  Roles and authority
P0-SG5-MS3  Versioned locking and supersession
```

## Coupled implementation sequence

The six tasks form a coupled mini-DAG rather than six isolated completions:

```text
A1  Draft the state vocabulary                    P0-SG3-MS1
A2  Define authoritative roles                    P0-SG5-MS1
A3  Build task and artifact schemas               P0-SG3-MS3 / P0-SG3-MS4
A4  Build dependency and staleness behavior       P0-SG3-MS5
A5  Finalize state transition cross-references    P0-SG3-MS1
A6  Implement locking and supersession            P0-SG5-MS3
A7  Run integrated Wave A validation
```

Tasks may overlap. No Wave A task may be declared complete while its cross-references conflict with another Wave A authority.

## P0-SG3-MS1 executable-enforcement requirement

The six originally listed MS1 artifacts remain required. They are necessary but not sufficient. MS1 must also provide an executable state machine, transition-event schema, and unit tests:

```text
src/control_plane/task_state_machine.py
tests/unit/test_task_state_machine.py
schemas/task_state_transition_event.schema.json
scripts/validate_task_state_model.py
```

The engine must evaluate current state, requested state, trigger, acting role and identity, conditions, artifacts, dependency states, review events, blockers, and event context. It must return `ALLOWED` or fail closed with a stable rejection reason.

MS1 cannot pass until executable legal, illegal, correction, staleness, supersession, role-separation, and self-approval tests pass and an independent technical reviewer approves the implementation.

## Provisional cross-reference rule

Until P0-SG5-MS1 and P0-SG3-MS5 are accepted, MS1 may enforce provisional role identifiers and lifecycle staleness hooks. Those provisional elements must be explicitly labeled and block final MS1 completion until integrated Wave A reconciliation passes.

---

# 19. Wave A v0.3.1 corrective authority implementation

## Implementation status

The coupled Wave A implementation entered correction after adversarial review of v0.2 and a follow-up
audit of v0.3. The v0.3.1 corrected candidate passes expanded internal validation, but the operative verdict
remains `CORRECTION_REQUIRED` until signed independent technical and governance re-review is complete.
RC0 remains `NOT_READY`.

## Authoritative execution model

- SQLite is the sole live operational authority and uses foreign keys, WAL locking, atomic transactions,
  expected revisions, and idempotency records.
- Ed25519-signed requests bind an active key to an actor and stable `principal_id`.
- Self-approval separation compares principals, so role switching or issuing another key cannot bypass it.
- The transition service derives roles, dependencies, conditions, artifacts, executor identity, and reviews
  from stored evidence. Callers cannot declare these facts in a transition request.
- Every allowed and rejected request enters an immutable, signed, hash-chained event log.
- Deterministic Git-tracked exports provide review and database reconstruction without becoming a second
  mutable workflow authority.

## Lateral-edit and correction behavior

A locked manuscript or governance artifact is never edited as the authoritative version. A correction opens
a new draft version. The predecessor remains current until the replacement validates, receives independent
signed review, is committed, and is locked. One atomic supersession operation then retains the predecessor,
makes the replacement current, and marks only material downstream descendants stale.

## Preserved prototype

The pre-hardening prototype is preserved in Git commit `bb7684c` and tag
`wave-a-ms1-v0.2-prehardening`. Its self-reported automated PASS is retained as historical evidence but its
implementation disposition is `CORRECTION_REQUIRED`. Formal supersession is pending signed re-review of v0.3.1.
