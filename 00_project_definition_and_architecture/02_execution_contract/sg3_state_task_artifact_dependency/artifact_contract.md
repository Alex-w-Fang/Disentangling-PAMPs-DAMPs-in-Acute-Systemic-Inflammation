# Artifact contract

An artifact is a versioned record tied to actual bytes, SHA-256, producer task, consumers, source hashes,
provenance, validation, retention, and sensitivity. Registration recomputes the checksum. Validation
rechecks bytes and every current source. Locked versions must be committed to Git and cannot be edited.
An edit is a new draft version; the old version stays authoritative until atomic supersession.
