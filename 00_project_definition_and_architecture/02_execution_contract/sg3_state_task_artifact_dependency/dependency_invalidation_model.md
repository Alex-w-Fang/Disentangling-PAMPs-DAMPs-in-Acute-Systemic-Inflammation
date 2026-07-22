# Dependency, invalidation, and staleness model

Edges are explicit task-to-task, artifact-to-task, or artifact-to-artifact relationships. Cycle-forming
edges are rejected. A material upstream replacement traverses only reachable descendants: previously
accepted tasks become `STALE`, unexecuted affected tasks become `NOT_READY`, and unrelated branches
remain unchanged. A nonmaterial edge never propagates without a signed materiality assessment.
