# Executable task-state model

## Authority and completion state

`task_state_model.yaml` is the machine-authoritative P0-SG3-MS1 transition contract. The executable interpreter is `src/control_plane/task_state_machine.py`. The CSV, Markdown explanation, test vectors, event schema, unit tests, and validation report are derived or test-facing views of that contract.

Automated validation is `PASS`, but P0-SG3-MS1 remains `AWAITING_REVIEW`. It cannot become `PASSED` until:

1. an independent technical reviewer approves the engine and contract;
2. the provisional role identifiers are reconciled with accepted P0-SG5-MS1;
3. the provisional staleness hooks are reconciled with accepted P0-SG3-MS5; and
4. integrated Wave A validation finds no cross-reference conflict.

## What the engine evaluates

Every request is evaluated as:

```text
current state
+ requested state
+ trigger
+ acting role and identity
+ required conditions
+ required artifacts
+ dependency states
+ required review events
+ active blocking conditions
+ event context
= ALLOWED or REJECTED with a reason code
```

Undeclared transitions are denied by default. A file existing or a process returning exit code zero is never sufficient to reach an accepted state.

## State semantics

| State | Core meaning | Executable | Reviewable | Success | Invalidatable |
|---|---|---:|---:|---:|---:|
| `DRAFT` | The task definition is incomplete. | No | No | No | No |
| `NOT_READY` | The contract is valid, but prerequisites are incomplete. | No | No | No | No |
| `READY` | Contract and preconditions validate; an executor may claim it. | Yes | No | No | No |
| `RUNNING` | An authorized executor owns an active recorded attempt. | Yes | No | No | No |
| `BLOCKED` | A recoverable operational condition prevents progress. | No | No | No | No |
| `AWAITING_REVIEW` | Outputs, schemas, checksums, provenance, and automated checks permit formal review. | No | Yes | No | No |
| `CORRECTION_REQUIRED` | Review found a remediable defect; the task is not accepted. | No | Yes | No | No |
| `PASSED` | All blocking criteria and required reviews passed without unresolved flags. | No | No | Yes | Yes |
| `PASSED_WITH_FLAGS` | Only predeclared, accepted, propagated nonblocking limitations remain. | No | No | Yes | Yes |
| `FAILED` | A blocking requirement or nonrecoverable execution condition failed. | No | No | No | No |
| `STALE` | Previously valid work is not current against present dependency versions. | No | No | No | No |
| `SUPERSEDED` | A formally linked newer identity replaced the task; audit access remains. | No | No | No | No |
| `CANCELLED` | Governance intentionally ended this task identity. | No | No | No | No |

### Important distinctions

- `DRAFT` means the task itself is incomplete. `NOT_READY` means the task is defined but its prerequisites are incomplete.
- `BLOCKED` is for recoverable operational conditions, not failed scientific acceptance criteria.
- `FAILED` requires a blocking or nonrecoverable condition. Retry is possible only through declared policy and authorization.
- `STALE` does not assert that the original execution was wrong; it asserts that the result is no longer current.
- `SUPERSEDED` and `CANCELLED` are terminal and have no outgoing transitions.
- `PASSED` and `PASSED_WITH_FLAGS` are accepted but nonterminal because invalidation and replacement must remain possible.

## Transition contract

Each of the 34 declared transitions exposes:

```yaml
from_state:
to_state:
trigger:
allowed_roles:
required_conditions:
required_artifacts:
required_review_events:
blocking_conditions:
transition_class:
event_record_required:
```

The engine checks these fields in fail-closed order. Rejection reason codes include:

- `UNKNOWN_CURRENT_STATE`
- `UNKNOWN_REQUESTED_STATE`
- `ILLEGAL_TRANSITION`
- `INVALID_TRIGGER`
- `ROLE_NOT_ALLOWED`
- `SELF_APPROVAL_PROHIBITED`
- `STALE_DEPENDENCY`
- `DEPENDENCY_NOT_ACCEPTED`
- `BLOCKING_CONDITION_PRESENT`
- `MISSING_REQUIRED_CONDITION`
- `MISSING_REQUIRED_ARTIFACT`
- `MISSING_REQUIRED_REVIEW`
- `MISSING_EVENT_RECORD`
- `INVALID_EVENT_RECORD`

## Provisional Wave A roles

MS1 currently enforces these identifiers:

```text
EXECUTOR
AUTOMATED_VALIDATOR
SCIENTIFIC_REVIEWER
TECHNICAL_STATISTICAL_REVIEWER
GOVERNANCE_SECURITY_REVIEWER
RC_AUTHORITY
SYSTEM_ORCHESTRATOR
```

The first six are required Wave A roles. `SYSTEM_ORCHESTRATOR` is a nonhuman deterministic actor for readiness and invalidation events. These identifiers are provisional pending P0-SG5-MS1. Elevated-risk and gate-critical review decisions reject the request when `actor_id == executor_id`, even if that identity holds a nominal reviewer role.

## Lifecycles

### Normal

```text
DRAFT -> NOT_READY -> READY -> RUNNING -> AWAITING_REVIEW -> PASSED
```

### Correction

```text
RUNNING
-> AWAITING_REVIEW
-> CORRECTION_REQUIRED
-> READY
-> RUNNING
-> AWAITING_REVIEW
-> PASSED or PASSED_WITH_FLAGS
```

### Staleness and rerun

```text
PASSED
-> STALE
-> READY
-> RUNNING
-> AWAITING_REVIEW
-> PASSED
```

The lifecycle edges are enforced here. Detailed targeted propagation, unaffected-branch behavior, and rerun-queue construction remain the authority of P0-SG3-MS5.

### Supersession

```text
PASSED v1 -> SUPERSEDED v1
PASSED v2 becomes authoritative only after its own required validation and review
```

The version, lock, replacement, and retained-history contract remains the authority of P0-SG5-MS3.

## Executable implementation

The engine can be called as a Python API:

```python
result = machine.transition(
    task_id=task_id,
    current_state=current_state,
    requested_state=requested_state,
    actor_role=actor_role,
    trigger=trigger,
    available_artifacts=available_artifacts,
    dependency_states=dependency_states,
    review_events=review_events,
    conditions=conditions,
    active_blocking_conditions=active_blockers,
    event_record=event_context,
    actor_id=actor_id,
    executor_id=executor_id,
)
```

It can also evaluate a JSON request from the command line:

```text
python src/control_plane/task_state_machine.py \
  --model 00_project_definition_and_architecture/02_execution_contract/sg3_state_task_artifact_dependency/task_state_model.yaml \
  --request request.json
```

Allowed requests exit zero and emit an auditable event matching `schemas/task_state_transition_event.schema.json`. Rejected requests exit nonzero and return a stable reason code.

## Verification

- `tests/test_vectors/legal_state_transitions.yaml`: one executable positive case for every declared transition.
- `tests/test_vectors/illegal_state_transitions.yaml`: default-deny, trigger, role, self-approval, condition, artifact, review, blocker, event, and stale-dependency failures.
- `tests/unit/test_task_state_machine.py`: engine, model, table, schema-surface, lifecycle, and terminal-state unit tests.
- `scripts/validate_task_state_model.py`: generates `reports/task_state_validation.json`.
- `scripts/validate_task_state_model.ps1`: portable launcher requiring an explicit Python executable.

The generated report records automated validation separately from independent technical review.
