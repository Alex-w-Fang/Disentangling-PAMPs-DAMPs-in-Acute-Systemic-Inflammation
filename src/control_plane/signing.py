"""Ed25519 identities with Windows-DPAPI protected private-key storage."""

from __future__ import annotations

import base64
import ctypes
import json
import os
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from .errors import canonical_json, utcnow


class KeyProtectionError(RuntimeError):
    pass


class _DataBlob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]


def _as_blob(data: bytes) -> tuple[_DataBlob, Any]:
    buffer = ctypes.create_string_buffer(data)
    blob = _DataBlob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_byte)))
    return blob, buffer


def _dpapi_protect(data: bytes, description: str) -> bytes:
    if os.name != "nt":
        raise KeyProtectionError("DPAPI key storage is available only on Windows")
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    in_blob, keepalive = _as_blob(data)
    out_blob = _DataBlob()
    result = crypt32.CryptProtectData(
        ctypes.byref(in_blob),
        description,
        None,
        None,
        None,
        0x1,
        ctypes.byref(out_blob),
    )
    del keepalive
    if not result:
        raise KeyProtectionError(f"CryptProtectData failed with {ctypes.GetLastError()}")
    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        kernel32.LocalFree(out_blob.pbData)


def _dpapi_unprotect(data: bytes) -> bytes:
    if os.name != "nt":
        raise KeyProtectionError("DPAPI key storage is available only on Windows")
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    in_blob, keepalive = _as_blob(data)
    out_blob = _DataBlob()
    result = crypt32.CryptUnprotectData(
        ctypes.byref(in_blob),
        None,
        None,
        None,
        None,
        0x1,
        ctypes.byref(out_blob),
    )
    del keepalive
    if not result:
        raise KeyProtectionError(f"CryptUnprotectData failed with {ctypes.GetLastError()}")
    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        kernel32.LocalFree(out_blob.pbData)


def public_key_b64(private_key: Ed25519PrivateKey) -> str:
    raw = private_key.public_key().public_bytes(
        serialization.Encoding.Raw,
        serialization.PublicFormat.Raw,
    )
    return base64.b64encode(raw).decode("ascii")


def sign_payload(private_key: Ed25519PrivateKey, payload: Any) -> str:
    signature = private_key.sign(canonical_json(payload).encode("utf-8"))
    return base64.b64encode(signature).decode("ascii")


def verify_payload(public_key_text: str, payload: Any, signature_text: str) -> bool:
    try:
        key = Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key_text))
        key.verify(base64.b64decode(signature_text), canonical_json(payload).encode("utf-8"))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


@dataclass(frozen=True)
class KeyDescriptor:
    key_id: str
    actor_id: str
    algorithm: str
    public_key: str
    created_at: str
    private_key_path: str


class KeyStore:
    """Create/load per-actor keys; private bytes never enter the repository."""

    def __init__(self, root: str | Path, *, forbidden_root: str | Path | None = None):
        self.root = Path(root).expanduser().resolve()
        self.forbidden_root = (
            Path(forbidden_root).resolve() if forbidden_root is not None else None
        )
        if self.forbidden_root is not None and self._is_within(self.root, self.forbidden_root):
            raise KeyProtectionError("Private key store must be outside the repository")
        self._private_cache: dict[str, Ed25519PrivateKey] = {}

    @staticmethod
    def _is_within(path: Path, parent: Path) -> bool:
        try:
            path.relative_to(parent)
            return True
        except ValueError:
            return False

    def generate(self, actor_id: str, key_id: str) -> KeyDescriptor:
        self.root.mkdir(parents=True, exist_ok=True)
        path = self.root / f"{key_id}.json"
        if path.exists():
            raise FileExistsError(f"Key already exists: {path}")
        private_key = Ed25519PrivateKey.generate()
        raw_private = private_key.private_bytes(
            serialization.Encoding.Raw,
            serialization.PrivateFormat.Raw,
            serialization.NoEncryption(),
        )
        created_at = utcnow()
        record = {
            "key_id": key_id,
            "actor_id": actor_id,
            "algorithm": "Ed25519",
            "protection": "WINDOWS_DPAPI_CURRENT_USER",
            "public_key": public_key_b64(private_key),
            "protected_private_key": base64.b64encode(
                _dpapi_protect(raw_private, f"PAMPDAMP:{actor_id}:{key_id}")
            ).decode("ascii"),
            "created_at": created_at,
        }
        path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
        return KeyDescriptor(
            key_id=key_id,
            actor_id=actor_id,
            algorithm="Ed25519",
            public_key=record["public_key"],
            created_at=created_at,
            private_key_path=str(path),
        )

    def load_private(self, key_id: str) -> Ed25519PrivateKey:
        if key_id in self._private_cache:
            return self._private_cache[key_id]
        path = self.root / f"{key_id}.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("protection") != "WINDOWS_DPAPI_CURRENT_USER":
            raise KeyProtectionError("Unsupported private-key protection")
        raw = _dpapi_unprotect(base64.b64decode(record["protected_private_key"]))
        key = Ed25519PrivateKey.from_private_bytes(raw)
        self._private_cache[key_id] = key
        return key

    def descriptor(self, key_id: str) -> KeyDescriptor:
        path = self.root / f"{key_id}.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        return KeyDescriptor(
            key_id=record["key_id"],
            actor_id=record["actor_id"],
            algorithm=record["algorithm"],
            public_key=record["public_key"],
            created_at=record["created_at"],
            private_key_path=str(path),
        )

    def sign(self, key_id: str, payload: Any) -> str:
        return sign_payload(self.load_private(key_id), payload)


def ephemeral_keypair() -> tuple[Ed25519PrivateKey, str]:
    private_key = Ed25519PrivateKey.generate()
    return private_key, public_key_b64(private_key)
