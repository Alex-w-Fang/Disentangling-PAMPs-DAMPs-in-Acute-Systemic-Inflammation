# Task contract

`task.schema.json` is the authority for executable task definitions. Unknown fields fail closed.
Identity, roles, dependencies, artifacts, facts, and reviews are resolved from the SQLite authority;
transition callers cannot assert them. Every mutation is signed, idempotent, revision-checked, and audited.

The `status` field uses the thirteen-state vocabulary. Exit status alone never satisfies acceptance.
Gate-critical passage requires the declared independent review roles and RC authorization.
