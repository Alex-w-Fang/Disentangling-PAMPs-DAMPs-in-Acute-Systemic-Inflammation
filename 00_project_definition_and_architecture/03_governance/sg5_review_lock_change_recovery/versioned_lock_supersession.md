# Versioned locking and supersession

Locking requires current bytes, schema validity, source currency, provenance, an independent signed review,
a clean Git commit, and RC authority. A locked checksum mismatch is tampering. Corrections create a new
version. Only after that replacement is independently reviewed and locked may one atomic operation mark
the predecessor `SUPERSEDED`, select the replacement as current, and invalidate material descendants.
