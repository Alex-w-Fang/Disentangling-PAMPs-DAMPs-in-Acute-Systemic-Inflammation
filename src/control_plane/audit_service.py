"""Deterministic Git exports, event-chain verification, and database reconstruction."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from .database import ControlPlaneDB
from .errors import canonical_json, sha256_text, utcnow
from .signing import verify_payload


EXPORT_TABLES = (
    "metadata",
    "actors",
    "identity_keys",
    "roles",
    "role_assignments",
    "tasks",
    "artifacts",
    "artifact_versions",
    "dependency_edges",
    "reviews",
    "task_facts",
    "events",
    "locks",
    "supersessions",
    "idempotency_records",
    "migration_records",
)


class AuditOperations:
    def __init__(self, database: ControlPlaneDB, export_directory: str | Path):
        self.database = database
        self.export_directory = Path(export_directory).resolve()

    @staticmethod
    def _atomic_write(path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(content, encoding="utf-8", newline="\n")
        os.replace(temporary, path)

    def export(self) -> dict[str, Any]:
        connection = self.database.connect()
        try:
            snapshot = {
                "schema_version": 1,
                "exported_at": utcnow(),
                "tables": {
                    table: [dict(row) for row in connection.execute(f"SELECT * FROM {table}")]
                    for table in EXPORT_TABLES
                },
            }
            last_sequence = connection.execute(
                "SELECT COALESCE(MAX(sequence),0) AS value FROM events"
            ).fetchone()["value"]
        finally:
            connection.close()
        snapshot["last_event_sequence"] = last_sequence
        snapshot_without_hash = canonical_json(snapshot)
        snapshot["snapshot_hash"] = sha256_text(snapshot_without_hash)
        events = snapshot["tables"]["events"]
        event_text = "".join(canonical_json(event) + "\n" for event in events)
        self._atomic_write(
            self.export_directory / "control_plane_snapshot.json",
            json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n",
        )
        self._atomic_write(self.export_directory / "control_plane_events.jsonl", event_text)
        manifest = {
            "schema_version": 1,
            "snapshot_file": "control_plane_snapshot.json",
            "events_file": "control_plane_events.jsonl",
            "last_event_sequence": last_sequence,
            "snapshot_hash": snapshot["snapshot_hash"],
            "exported_at": snapshot["exported_at"],
        }
        self._atomic_write(
            self.export_directory / "control_plane_export_manifest.json",
            json.dumps(manifest, indent=2) + "\n",
        )
        with self.database.transaction() as connection:
            connection.execute(
                """UPDATE export_state SET last_exported_sequence=?,status='CURRENT',exported_at=?
                   WHERE singleton=1""",
                (last_sequence, utcnow()),
            )
        return manifest

    def verify(self) -> dict[str, Any]:
        integrity = self.database.integrity_check()
        errors: list[dict[str, Any]] = []
        previous_hash = "GENESIS"
        connection = self.database.connect()
        try:
            keys = {
                row["key_id"]: row["public_key"]
                for row in connection.execute("SELECT key_id,public_key FROM identity_keys")
            }
            events = list(connection.execute("SELECT * FROM events ORDER BY sequence"))
            export_state = dict(connection.execute(
                "SELECT * FROM export_state WHERE singleton=1").fetchone())
        finally:
            connection.close()
        for row in events:
            payload = json.loads(row["payload_json"])
            hash_record = {
                "event_id": row["event_id"],
                "event_type": row["event_type"],
                "decision": row["decision"],
                "reason_code": row["reason_code"],
                "actor_id": row["actor_id"],
                "key_id": row["key_id"],
                "object_kind": row["object_kind"],
                "object_id": row["object_id"],
                "idempotency_key": row["idempotency_key"],
                "request_hash": row["request_hash"],
                "payload": payload,
                "request_signature": row["request_signature"],
                "previous_event_hash": row["previous_event_hash"],
                "created_at": row["created_at"],
            }
            calculated = sha256_text(canonical_json(hash_record))
            if row["previous_event_hash"] != previous_hash:
                errors.append({"sequence": row["sequence"], "code": "CHAIN_BREAK"})
            if calculated != row["event_hash"]:
                errors.append({"sequence": row["sequence"], "code": "EVENT_HASH_MISMATCH"})
            public_key = keys.get(row["audit_key_id"])
            if not public_key or not verify_payload(
                public_key, {"event_hash": row["event_hash"]}, row["audit_signature"]
            ):
                errors.append({"sequence": row["sequence"], "code": "AUDIT_SIGNATURE_INVALID"})
            request_key = keys.get(row["key_id"])
            if row["decision"] == "ALLOWED" and row["request_signature"]:
                request_payload = payload.get("request_payload")
                signed_content = {"actor_id": row["actor_id"], "key_id": row["key_id"],
                                  "idempotency_key": row["idempotency_key"],
                                  "payload": request_payload}
                if (request_payload is None or not request_key
                        or not verify_payload(request_key, signed_content, row["request_signature"])):
                    errors.append({"sequence": row["sequence"], "code": "REQUEST_SIGNATURE_INVALID"})
            previous_hash = row["event_hash"]
        manifest_path = self.export_directory / "control_plane_export_manifest.json"
        export_manifest = None
        if manifest_path.is_file():
            export_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if export_manifest["last_event_sequence"] != export_state["last_exported_sequence"]:
                errors.append({"code": "EXPORT_SEQUENCE_MISMATCH"})
            snapshot_path = self.export_directory / export_manifest["snapshot_file"]
            if snapshot_path.is_file():
                snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
                embedded_hash = snapshot.pop("snapshot_hash", None)
                calculated_hash = sha256_text(canonical_json(snapshot))
                if (embedded_hash != calculated_hash
                        or export_manifest["snapshot_hash"] != calculated_hash):
                    errors.append({"code": "SNAPSHOT_HASH_MISMATCH"})
            else:
                errors.append({"code": "SNAPSHOT_MISSING"})
        elif events:
            errors.append({"code": "EXPORT_MANIFEST_MISSING"})
        if export_state["status"] != "CURRENT":
            errors.append({"code": "AUDIT_EXPORT_PENDING"})
        return {
            "validation_status": "PASS" if integrity["ok"] and not errors else "FAIL",
            "database_integrity": integrity,
            "event_count": len(events),
            "last_event_hash": previous_hash,
            "export_state": export_state,
            "export_manifest": export_manifest,
            "errors": errors,
            "verified_at": utcnow(),
        }

    @staticmethod
    def rebuild(snapshot_path: str | Path, target_database: str | Path) -> dict[str, Any]:
        snapshot = json.loads(Path(snapshot_path).read_text(encoding="utf-8"))
        supplied_hash = snapshot.pop("snapshot_hash")
        if sha256_text(canonical_json(snapshot)) != supplied_hash:
            raise ValueError("Snapshot hash mismatch")
        target = Path(target_database)
        if target.exists():
            raise FileExistsError("Refusing to overwrite an existing control-plane database")
        database = ControlPlaneDB(target)
        database.initialize()
        with database.transaction() as connection:
            for table in reversed(EXPORT_TABLES):
                if table in {"metadata"}:
                    continue
                connection.execute(f"DELETE FROM {table}")
            connection.execute("DELETE FROM metadata")
            for table in EXPORT_TABLES:
                rows = snapshot["tables"].get(table, [])
                for row in rows:
                    columns = list(row)
                    placeholders = ",".join("?" for _ in columns)
                    connection.execute(
                        f"INSERT INTO {table}({','.join(columns)}) VALUES({placeholders})",
                        tuple(row[column] for column in columns),
                    )
            connection.execute(
                """UPDATE export_state SET last_exported_sequence=?,status='CURRENT',exported_at=?
                   WHERE singleton=1""",
                (snapshot["last_event_sequence"], snapshot["exported_at"]),
            )
        return {
            "status": "REBUILT",
            "database": str(target.resolve()),
            "event_count": len(snapshot["tables"].get("events", [])),
            "snapshot_hash": supplied_hash,
        }
