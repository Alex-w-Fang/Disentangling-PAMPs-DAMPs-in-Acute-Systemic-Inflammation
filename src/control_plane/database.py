"""SQLite authority store, migrations, locking probe, and append-only audit log."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Mapping

from .errors import canonical_json, sha256_text, utcnow


SCHEMA_VERSION = 1


SCHEMA_SQL = r"""
CREATE TABLE IF NOT EXISTS metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS actors (
    actor_id TEXT PRIMARY KEY,
    principal_id TEXT NOT NULL,
    display_name TEXT NOT NULL,
    actor_type TEXT NOT NULL CHECK(actor_type IN ('PERSON','SERVICE','SYSTEM')),
    status TEXT NOT NULL CHECK(status IN ('ACTIVE','SUSPENDED','REVOKED')),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS identity_keys (
    key_id TEXT PRIMARY KEY,
    actor_id TEXT NOT NULL REFERENCES actors(actor_id),
    algorithm TEXT NOT NULL CHECK(algorithm = 'Ed25519'),
    public_key TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('ACTIVE','REVOKED')),
    created_at TEXT NOT NULL,
    revoked_at TEXT
);

CREATE TABLE IF NOT EXISTS roles (
    role_name TEXT PRIMARY KEY,
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS role_assignments (
    actor_id TEXT NOT NULL REFERENCES actors(actor_id),
    role_name TEXT NOT NULL REFERENCES roles(role_name),
    assigned_by TEXT,
    assigned_at TEXT NOT NULL,
    expires_at TEXT,
    status TEXT NOT NULL CHECK(status IN ('ACTIVE','REVOKED')),
    PRIMARY KEY(actor_id, role_name)
);

CREATE TABLE IF NOT EXISTS tasks (
    task_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    risk_class TEXT NOT NULL,
    state TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 0,
    contract_json TEXT NOT NULL,
    executor_actor_id TEXT REFERENCES actors(actor_id),
    attempt_id TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS artifacts (
    artifact_id TEXT PRIMARY KEY,
    artifact_type TEXT NOT NULL,
    current_version TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS artifact_versions (
    artifact_id TEXT NOT NULL REFERENCES artifacts(artifact_id),
    version TEXT NOT NULL,
    path TEXT NOT NULL,
    checksum TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('DRAFT','VALIDATED','LOCKED','STALE','SUPERSEDED','REJECTED')),
    producer_task TEXT REFERENCES tasks(task_id),
    schema_ref TEXT,
    source_hashes_json TEXT NOT NULL,
    provenance_json TEXT NOT NULL,
    validation_json TEXT NOT NULL,
    retention_rule TEXT NOT NULL,
    sensitivity_classification TEXT NOT NULL,
    git_commit TEXT,
    revision INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY(artifact_id, version),
    UNIQUE(path, version)
);

CREATE TABLE IF NOT EXISTS dependency_edges (
    edge_id TEXT PRIMARY KEY,
    source_kind TEXT NOT NULL CHECK(source_kind IN ('TASK','ARTIFACT')),
    source_id TEXT NOT NULL,
    source_version TEXT,
    target_kind TEXT NOT NULL CHECK(target_kind IN ('TASK','ARTIFACT')),
    target_id TEXT NOT NULL,
    target_version TEXT,
    edge_type TEXT NOT NULL CHECK(edge_type IN ('TASK_DEPENDS_ON_TASK','TASK_CONSUMES_ARTIFACT','ARTIFACT_DERIVED_FROM_ARTIFACT')),
    materiality TEXT NOT NULL CHECK(materiality IN ('MATERIAL','NONMATERIAL')),
    active INTEGER NOT NULL CHECK(active IN (0,1)),
    created_at TEXT NOT NULL,
    UNIQUE(source_kind, source_id, source_version, target_kind, target_id, target_version, edge_type)
);

CREATE TABLE IF NOT EXISTS reviews (
    review_id TEXT PRIMARY KEY,
    subject_kind TEXT NOT NULL CHECK(subject_kind IN ('TASK','ARTIFACT','WAVE')),
    subject_id TEXT NOT NULL,
    subject_version TEXT,
    event_type TEXT NOT NULL,
    verdict TEXT NOT NULL CHECK(verdict IN ('APPROVED','APPROVED_WITH_FLAGS','CORRECTION_REQUIRED','REJECTED')),
    actor_id TEXT NOT NULL REFERENCES actors(actor_id),
    principal_id TEXT NOT NULL,
    role_name TEXT NOT NULL REFERENCES roles(role_name),
    key_id TEXT NOT NULL REFERENCES identity_keys(key_id),
    payload_json TEXT NOT NULL,
    request_signature TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS task_facts (
    task_id TEXT NOT NULL REFERENCES tasks(task_id),
    fact_name TEXT NOT NULL,
    value INTEGER NOT NULL CHECK(value IN (0,1)),
    source_event_id TEXT NOT NULL,
    actor_id TEXT NOT NULL REFERENCES actors(actor_id),
    recorded_at TEXT NOT NULL,
    PRIMARY KEY(task_id, fact_name)
);

CREATE TABLE IF NOT EXISTS events (
    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL UNIQUE,
    event_type TEXT NOT NULL,
    decision TEXT NOT NULL CHECK(decision IN ('ALLOWED','REJECTED')),
    reason_code TEXT NOT NULL,
    actor_id TEXT,
    key_id TEXT,
    object_kind TEXT,
    object_id TEXT,
    idempotency_key TEXT,
    request_hash TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    request_signature TEXT,
    previous_event_hash TEXT NOT NULL,
    event_hash TEXT NOT NULL UNIQUE,
    audit_key_id TEXT NOT NULL,
    audit_signature TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS locks (
    lock_id TEXT PRIMARY KEY,
    artifact_id TEXT NOT NULL,
    version TEXT NOT NULL,
    checksum TEXT NOT NULL,
    git_commit TEXT NOT NULL,
    actor_id TEXT NOT NULL REFERENCES actors(actor_id),
    principal_id TEXT NOT NULL,
    key_id TEXT NOT NULL REFERENCES identity_keys(key_id),
    event_id TEXT NOT NULL REFERENCES events(event_id),
    locked_at TEXT NOT NULL,
    FOREIGN KEY(artifact_id, version) REFERENCES artifact_versions(artifact_id, version),
    UNIQUE(artifact_id, version)
);

CREATE TABLE IF NOT EXISTS supersessions (
    supersession_id TEXT PRIMARY KEY,
    artifact_id TEXT NOT NULL,
    old_version TEXT NOT NULL,
    new_version TEXT NOT NULL,
    rationale TEXT NOT NULL,
    actor_id TEXT NOT NULL REFERENCES actors(actor_id),
    principal_id TEXT NOT NULL,
    key_id TEXT NOT NULL REFERENCES identity_keys(key_id),
    event_id TEXT NOT NULL REFERENCES events(event_id),
    created_at TEXT NOT NULL,
    FOREIGN KEY(artifact_id, old_version) REFERENCES artifact_versions(artifact_id, version),
    FOREIGN KEY(artifact_id, new_version) REFERENCES artifact_versions(artifact_id, version),
    UNIQUE(artifact_id, old_version, new_version)
);

CREATE TABLE IF NOT EXISTS idempotency_records (
    actor_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    request_hash TEXT NOT NULL,
    response_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY(actor_id, idempotency_key)
);

CREATE TABLE IF NOT EXISTS export_state (
    singleton INTEGER PRIMARY KEY CHECK(singleton = 1),
    last_exported_sequence INTEGER NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('CURRENT','AUDIT_EXPORT_PENDING')),
    exported_at TEXT
);
INSERT OR IGNORE INTO export_state(singleton, last_exported_sequence, status) VALUES (1, 0, 'CURRENT');

CREATE TABLE IF NOT EXISTS migration_records (
    migration_id TEXT PRIMARY KEY,
    description TEXT NOT NULL,
    source_commit TEXT,
    source_hashes_json TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON events
BEGIN SELECT RAISE(ABORT, 'events are append-only'); END;
CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON events
BEGIN SELECT RAISE(ABORT, 'events are append-only'); END;
CREATE TRIGGER IF NOT EXISTS reviews_no_update BEFORE UPDATE ON reviews
BEGIN SELECT RAISE(ABORT, 'reviews are append-only'); END;
CREATE TRIGGER IF NOT EXISTS reviews_no_delete BEFORE DELETE ON reviews
BEGIN SELECT RAISE(ABORT, 'reviews are append-only'); END;
CREATE TRIGGER IF NOT EXISTS locks_no_update BEFORE UPDATE ON locks
BEGIN SELECT RAISE(ABORT, 'locks are append-only'); END;
CREATE TRIGGER IF NOT EXISTS locks_no_delete BEFORE DELETE ON locks
BEGIN SELECT RAISE(ABORT, 'locks are append-only'); END;
CREATE TRIGGER IF NOT EXISTS supersessions_no_update BEFORE UPDATE ON supersessions
BEGIN SELECT RAISE(ABORT, 'supersessions are append-only'); END;
CREATE TRIGGER IF NOT EXISTS supersessions_no_delete BEFORE DELETE ON supersessions
BEGIN SELECT RAISE(ABORT, 'supersessions are append-only'); END;
"""


class FilesystemLockingError(RuntimeError):
    pass


class ControlPlaneDB:
    def __init__(self, path: str | Path):
        self.path = Path(path).resolve()

    def connect(self, timeout: float = 30.0) -> sqlite3.Connection:
        connection = sqlite3.connect(
            self.path,
            timeout=timeout,
            isolation_level=None,
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=5000")
        connection.execute("PRAGMA synchronous=FULL")
        return connection

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = self.connect()
        try:
            mode = connection.execute("PRAGMA journal_mode=WAL").fetchone()[0]
            if str(mode).lower() != "wal":
                raise FilesystemLockingError(f"SQLite WAL unavailable: {mode}")
            connection.executescript(SCHEMA_SQL)
            connection.execute(
                "INSERT OR REPLACE INTO metadata(key,value) VALUES('schema_version',?)",
                (str(SCHEMA_VERSION),),
            )
            connection.execute(
                "INSERT OR IGNORE INTO metadata(key,value) VALUES('created_at',?)",
                (utcnow(),),
            )
        finally:
            connection.close()
        self.probe_locking()

    def probe_locking(self) -> None:
        first = self.connect(timeout=0.2)
        second = self.connect(timeout=0.2)
        saw_lock = False
        try:
            first.execute("BEGIN IMMEDIATE")
            try:
                second.execute("BEGIN IMMEDIATE")
            except sqlite3.OperationalError as exc:
                if "locked" in str(exc).lower():
                    saw_lock = True
                else:
                    raise FilesystemLockingError(str(exc)) from exc
            finally:
                if second.in_transaction:
                    second.rollback()
            first.rollback()
            second.execute("BEGIN IMMEDIATE")
            second.rollback()
        finally:
            if first.in_transaction:
                first.rollback()
            if second.in_transaction:
                second.rollback()
            first.close()
            second.close()
        if not saw_lock:
            raise FilesystemLockingError("Concurrent-writer lock was not enforced")

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        connection = self.connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.commit()
        except Exception:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def append_event(
        self,
        connection: sqlite3.Connection,
        *,
        event_type: str,
        decision: str,
        reason_code: str,
        actor_id: str | None,
        key_id: str | None,
        object_kind: str | None,
        object_id: str | None,
        idempotency_key: str | None,
        request_hash: str,
        payload: Mapping[str, Any],
        request_signature: str | None,
        audit_key_id: str,
        audit_signer: Any,
    ) -> tuple[str, str]:
        previous = connection.execute(
            "SELECT event_hash FROM events ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        previous_hash = previous["event_hash"] if previous else "GENESIS"
        event_id = str(uuid.uuid4())
        created_at = utcnow()
        hash_record = {
            "event_id": event_id,
            "event_type": event_type,
            "decision": decision,
            "reason_code": reason_code,
            "actor_id": actor_id,
            "key_id": key_id,
            "object_kind": object_kind,
            "object_id": object_id,
            "idempotency_key": idempotency_key,
            "request_hash": request_hash,
            "payload": payload,
            "request_signature": request_signature,
            "previous_event_hash": previous_hash,
            "created_at": created_at,
        }
        event_hash = sha256_text(canonical_json(hash_record))
        audit_signature = audit_signer({"event_hash": event_hash})
        connection.execute(
            """INSERT INTO events(
                event_id,event_type,decision,reason_code,actor_id,key_id,
                object_kind,object_id,idempotency_key,request_hash,payload_json,request_signature,
                previous_event_hash,event_hash,audit_key_id,audit_signature,created_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                event_id,
                event_type,
                decision,
                reason_code,
                actor_id,
                key_id,
                object_kind,
                object_id,
                idempotency_key,
                request_hash,
                canonical_json(payload),
                request_signature,
                previous_hash,
                event_hash,
                audit_key_id,
                audit_signature,
                created_at,
            ),
        )
        connection.execute(
            "UPDATE export_state SET status='AUDIT_EXPORT_PENDING' WHERE singleton=1"
        )
        return event_id, event_hash

    def row(self, sql: str, parameters: tuple[Any, ...] = ()) -> sqlite3.Row | None:
        connection = self.connect()
        try:
            return connection.execute(sql, parameters).fetchone()
        finally:
            connection.close()

    def rows(self, sql: str, parameters: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
        connection = self.connect()
        try:
            return list(connection.execute(sql, parameters).fetchall())
        finally:
            connection.close()

    def integrity_check(self) -> dict[str, Any]:
        connection = self.connect()
        try:
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            foreign = list(connection.execute("PRAGMA foreign_key_check").fetchall())
            mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
        finally:
            connection.close()
        return {
            "integrity_check": integrity,
            "foreign_key_violations": [dict(row) for row in foreign],
            "journal_mode": mode,
            "ok": integrity == "ok" and not foreign and str(mode).lower() == "wal",
        }


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4()}"
