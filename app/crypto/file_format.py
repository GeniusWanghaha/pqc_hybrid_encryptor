from __future__ import annotations

import base64
import json
import struct
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app import VERSION
from app.crypto.errors import EnvelopeFormatError, UnsupportedAlgorithmError
from app.crypto.hashes import sha256_bytes
from app.crypto.mlkem_provider import SUPPORTED_KEMS, normalize_kem_alg

MAGIC = b"PQHFE1"
HEADER_LEN_SIZE = 4
SUPPORTED_MODES = ("classic", "pqc", "hybrid")
AEAD_ALG = "AES-256-GCM"
KDF_ALG = "HKDF-SHA256"


def b64e(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def b64d(value: str, field_name: str = "field") -> bytes:
    try:
        return base64.b64decode(value.encode("ascii"), validate=True)
    except Exception as exc:
        raise EnvelopeFormatError(f"Invalid base64 in {field_name}.") from exc


def canonical_json_bytes(obj: dict[str, Any]) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def compute_aad_hash(header_without_hash: dict[str, Any]) -> str:
    return sha256_bytes(canonical_json_bytes(header_without_hash))


def finalize_header(header_without_hash: dict[str, Any]) -> dict[str, Any]:
    header = dict(header_without_hash)
    header["aad_hash"] = compute_aad_hash(header_without_hash)
    return header


def aad_bytes(header: dict[str, Any]) -> bytes:
    return canonical_json_bytes(header)


def validate_aad_hash(header: dict[str, Any]) -> None:
    if "aad_hash" not in header:
        raise EnvelopeFormatError("Header missing aad_hash.")
    expected = compute_aad_hash({key: value for key, value in header.items() if key != "aad_hash"})
    if header["aad_hash"] != expected:
        raise EnvelopeFormatError("Header aad_hash mismatch; envelope metadata may be tampered.")


def _require_fields(header: dict[str, Any], fields: list[str]) -> None:
    missing = [field for field in fields if field not in header]
    if missing:
        raise EnvelopeFormatError(f"Header missing required field(s): {', '.join(missing)}")


def validate_header(header: dict[str, Any]) -> None:
    common = [
        "version",
        "mode",
        "kem_alg",
        "aead",
        "kdf",
        "salt_b64",
        "nonce_b64",
        "original_filename",
        "original_size",
        "plaintext_sha256",
        "created_at",
        "aad_hash",
    ]
    _require_fields(header, common)
    if header["version"] != VERSION:
        raise UnsupportedAlgorithmError(f"Unsupported envelope version: {header['version']}")
    mode = str(header["mode"]).lower()
    if mode not in SUPPORTED_MODES:
        raise UnsupportedAlgorithmError(f"Unsupported mode: {header['mode']}")
    if header["aead"] != AEAD_ALG:
        raise UnsupportedAlgorithmError(f"Unsupported AEAD: {header['aead']}")
    if header["kdf"] != KDF_ALG:
        raise UnsupportedAlgorithmError(f"Unsupported KDF: {header['kdf']}")
    normalize_kem_alg(str(header["kem_alg"]))
    if mode in ("classic", "hybrid"):
        _require_fields(header, ["x25519_ephemeral_public_b64"])
    if mode in ("pqc", "hybrid"):
        _require_fields(header, ["mlkem_ciphertext_b64"])
    b64d(header["salt_b64"], "salt_b64")
    b64d(header["nonce_b64"], "nonce_b64")
    validate_aad_hash(header)


def write_envelope(path: str | Path, header: dict[str, Any], ciphertext: bytes) -> None:
    header_bytes = canonical_json_bytes(header)
    output = MAGIC + struct.pack(">I", len(header_bytes)) + header_bytes + ciphertext
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(output)


def read_envelope(path: str | Path) -> tuple[dict[str, Any], bytes]:
    data = Path(path).read_bytes()
    if len(data) < len(MAGIC) + HEADER_LEN_SIZE or not data.startswith(MAGIC):
        raise EnvelopeFormatError("Invalid magic bytes; not a PQHFE1 envelope.")
    offset = len(MAGIC)
    header_len = struct.unpack(">I", data[offset : offset + HEADER_LEN_SIZE])[0]
    offset += HEADER_LEN_SIZE
    if header_len <= 0 or offset + header_len > len(data):
        raise EnvelopeFormatError("Invalid envelope header length.")
    try:
        header = json.loads(data[offset : offset + header_len].decode("utf-8"))
    except Exception as exc:
        raise EnvelopeFormatError("Header JSON is invalid.") from exc
    ciphertext = data[offset + header_len :]
    if not isinstance(header, dict):
        raise EnvelopeFormatError("Header JSON must be an object.")
    validate_header(header)
    return header, ciphertext
