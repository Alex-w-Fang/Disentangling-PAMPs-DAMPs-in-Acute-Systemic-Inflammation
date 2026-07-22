# Roles and authority

Identity is an Ed25519 key bound to an actor and a stable `principal_id`. Authorization is derived from
active registry assignments. Missing, invalid, unknown, expired, suspended, or revoked identities fail
closed. Approval independence compares principals rather than role labels or keys, so issuing a second
key cannot bypass self-approval rules. `person:27fan` bootstraps RC authority; `service:codex` executes;
`system:audit` validates and orchestrates. If 27fan authors an artifact, another principal must approve it.
