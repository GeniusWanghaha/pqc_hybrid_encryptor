from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app import VERSION
from app.crypto import aes_gcm
from app.crypto.file_format import AEAD_ALG, KDF_ALG, aad_bytes, b64e, finalize_header, now_iso, write_envelope
from app.crypto.hashes import sha256_file
from app.crypto.hkdf import HKDF_SALT_SIZE, derive_aes_key
from app.crypto.hybrid_kem import encapsulate, normalize_mode
from app.crypto.key_store import load_public_key
from app.crypto.mlkem_provider import normalize_kem_alg, provider_status
from app.utils.validators import ensure_parent, require_existing_file


@dataclass
class EncryptResult:
    input_path: Path
    output_path: Path
    plaintext_sha256: str
    ciphertext_sha256: str
    header: dict[str, Any]
    timings: dict[str, float] = field(default_factory=dict)
    provider_name: str = ""


def encrypt_file(
    input_path: str | Path,
    public_key_path: str | Path,
    output_path: str | Path,
    mode: str,
    kem_alg: str | None = None,
) -> EncryptResult:
    source = require_existing_file(input_path, "input file")
    public_key = load_public_key(public_key_path)
    selected_mode = normalize_mode(mode)
    selected_kem = normalize_kem_alg(kem_alg or public_key["kem_alg"])
    target = ensure_parent(output_path)
    timings: dict[str, float] = {}

    total_start = time.perf_counter()
    plaintext = source.read_bytes()
    plaintext_hash = sha256_file(source)

    kem_result = encapsulate(public_key, selected_mode, selected_kem)
    timings.update(kem_result.timings)

    salt = os.urandom(HKDF_SALT_SIZE)
    nonce = os.urandom(aes_gcm.AES_GCM_NONCE_SIZE)
    start = time.perf_counter()
    aes_key = derive_aes_key(kem_result.shared_material, salt, selected_mode, selected_kem)
    timings["hkdf_time"] = time.perf_counter() - start

    header_without_hash: dict[str, Any] = {
        "version": VERSION,
        "mode": selected_mode,
        "kem_alg": selected_kem,
        "aead": AEAD_ALG,
        "kdf": KDF_ALG,
        "salt_b64": b64e(salt),
        "nonce_b64": b64e(nonce),
        "original_filename": source.name,
        "original_size": source.stat().st_size,
        "plaintext_sha256": plaintext_hash,
        "created_at": now_iso(),
        "public_key_fingerprint": public_key["fingerprint"],
        "mlkem_provider": provider_status().name,
        "mlkem_provider_educational_fallback": provider_status().educational_fallback,
    }
    header_without_hash.update(kem_result.header_fields)
    header = finalize_header(header_without_hash)

    start = time.perf_counter()
    ciphertext = aes_gcm.encrypt(aes_key, nonce, plaintext, aad_bytes(header))
    timings["aes_encrypt_time"] = time.perf_counter() - start
    write_envelope(target, header, ciphertext)
    timings["total_encrypt_time"] = time.perf_counter() - total_start
    timings.setdefault("total_decrypt_time", 0.0)
    ciphertext_hash = sha256_file(target)
    return EncryptResult(source, target, plaintext_hash, ciphertext_hash, header, timings, provider_status().name)
