# Wave A workflow CLI

The `workflow` entry point is installed by `pip install -e .`. It can also be invoked without installation:

```powershell
$env:PYTHONPATH = 'src'
python -m control_plane.cli --root . status
```

## Authority and inspection

```text
workflow init
workflow status [--task-id ID]
workflow ready
workflow graph
workflow artifacts
workflow explain-block TASK_ID
```

`init` performs the E: filesystem WAL/exclusive-writer probe, creates the SQLite schema, generates
DPAPI-protected Ed25519 keys outside the repository, and registers `person:27fan`, `service:codex`, and
`system:audit`. A failed locking probe aborts; there is no storage or CPU-style fallback authority.

## Signed task operations

```text
workflow task-register TASK.yaml
workflow transition TASK_ID REQUESTED_STATE TRIGGER --expected-state STATE --expected-revision N
workflow fact-record TASK_ID FACT_NAME [--value true|false]
workflow review TASK|ARTIFACT|WAVE SUBJECT_ID EVENT VERDICT ROLE --rationale TEXT
```

Every mutation accepts optional `--actor`, `--key-id`, and `--idempotency-key`. Defaults select the
bootstrap key for the default actor. The CLI signs the exact canonical request; roles and principal identity
are derived from the registry. Use `blocker:CONDITION_NAME` with `fact-record` for an active blocker.

## Artifact, dependency, and correction operations

```text
workflow artifact-register ARTIFACT.yaml
workflow artifact-validate ARTIFACT_ID VERSION
workflow artifact-revise ARTIFACT_ID OLD_VERSION NEW_VERSION NEW_PATH --reason TEXT
workflow dependency-add EDGE.yaml
workflow lock ARTIFACT_ID VERSION --rationale TEXT
workflow supersede ARTIFACT_ID OLD_VERSION NEW_VERSION --rationale TEXT
workflow invalidate --from ARTIFACT_ID --cause TEXT
```

`artifact-revise` registers existing replacement bytes as a new draft. It never changes the locked
predecessor. Lock and supersession require current deterministic audit exports, actual checksums, Git commits,
signed independent review, and RC authority.

## Audit and recovery

```text
workflow audit-export
workflow audit-verify
workflow audit-rebuild SNAPSHOT_JSON NEW_DATABASE
```

The runtime database is ignored by Git. Export writes a deterministic materialized snapshot, JSONL event
chain, and manifest under `00_project_definition_and_architecture/manifests/control_plane/`. Verification
checks SQLite integrity, foreign keys, the event hash chain, audit signatures, allowed request signatures,
snapshot hash, and export parity. Rebuild refuses to overwrite an existing database.

Exit code `0` means the requested operation was allowed or validation passed. Exit code `2` means a
fail-closed rejection. JSON output always includes a stable `reason_code`.
