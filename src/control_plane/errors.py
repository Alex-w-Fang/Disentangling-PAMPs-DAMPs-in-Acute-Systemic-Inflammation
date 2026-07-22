"""Shared immutable result types and deterministic serialization helpers."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Mapping


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def canonical_json(value: Any) -> str:
    """Return the exact UTF-8 JSON representation used for signatures/hashes."""
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class Decision:
    decision: str
    reason_code: str
    message: str
    event_id: str | None = None
    object_id: str | None = None
    revision: int | None = None
    transition_id: str | None = None
    affected_objects: tuple[str, ...] = field(default_factory=tuple)
    details: Mapping[str, Any] = field(default_factory=dict)

    @property
    def allowed(self) -> bool:
        return self.decision == "ALLOWED"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def allowed_result(cls, message: str, **kwargs: Any) -> "Decision":
        return cls("ALLOWED", "OK", message, **kwargs)

    @classmethod
    def rejected(cls, reason_code: str, message: str, **kwargs: Any) -> "Decision":
        return cls("REJECTED", reason_code, message, **kwargs)
