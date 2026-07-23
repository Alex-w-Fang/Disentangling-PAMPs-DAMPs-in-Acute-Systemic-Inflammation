"""Refresh the reviewable v0.3 file/hash index after live bootstrap."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "00_project_definition_and_architecture" / "phase_0_artifact_index.yaml"
EXCLUDED_PARTS = {".git", ".control_plane", "__pycache__", ".pytest_cache"}


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest().upper()


def main() -> int:
    artifacts = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or path == INDEX or any(part in EXCLUDED_PARTS for part in path.parts):
            continue
        relative = path.relative_to(ROOT).as_posix()
        artifacts.append({
            "artifact_id": f"WAVE-A-FILE-{len(artifacts)+1:04d}",
            "artifact_type": "project_file", "path": relative,
            "content_checksum": digest(path), "checksum_algorithm": "SHA-256",
            "version": "0.3.1", "status": "CURRENT_UNLESS_SUPERSEDED_IN_CONTROL_PLANE",
            "sensitivity_classification": "INTERNAL_PROJECT_METADATA",
        })
    payload = {
        "artifact_id": "P0-ORCH-A3", "artifact_type": "phase_artifact_index",
        "schema_version": "1.0.0", "phase": "P0", "version": "0.3.1",
        "status": "ACTIVE_AWAITING_REVIEW", "generated_at": datetime.now(timezone.utc).isoformat(),
        "index_scope": "All v0.3 project files except runtime DB, private keys, Git internals, caches, and this self-index.",
        "artifact_count": len(artifacts), "self_checksum_policy": "INDEX_EXCLUDED_TO_AVOID_RECURSION",
        "baseline_commit": "bb7684c", "baseline_tag": "wave-a-ms1-v0.2-prehardening",
        "artifacts": artifacts,
    }
    INDEX.write_text(json.dumps(payload, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"artifact_count": len(artifacts), "index": str(INDEX)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
