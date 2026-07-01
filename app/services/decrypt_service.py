from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.crypto import aes_gcm
from app.crypto.file_format import aad_bytes, b64d, read_envelope
from app.crypto.hashes import sha256_file
from app.crypto.hkdf import derive_aes_key
from app.crypto.hybrid_kem import decapsulate
from app.crypto.key_store import load_private_key
from app.utils.validators import ensure_parent, require_existing_file


@dataclass
class DecryptResult:
    input_path: Path
    output_path: Path
    plaintext_sha256: str
    expected_plaintext_sha256: str
    hash_matches: bool
    header: dict[str, Any]
    timings: dict[str, float] = field(default_factory=dict)


def decrypt_file(
    input_path: str | Path,
    private_key_path: str | Path,
    password: str,
    output_path: str | Path,
) -> DecryptResult:
    source = require_existing_file(input_path, "encrypted file")
    target = ensure_parent(output_path)
    total_start = time.perf_counter()
    private_key = load_private_key(private_key_path, password)
    header, ciphertext = read_envelope(source)
    timings: dict[str, float] = {}

    kem_result = decapsulate(private_key, header)
    timings.update(kem_result.timings)

    salt = b64d(header["salt_b64"], "salt_b64")
    nonce = b64d(header["nonce_b64"], "nonce_b64")
    start = time.perf_counter()
    aes_key = derive_aes_key(kem_result.shared_material, salt, header["mode"], header["kem_alg"])
    timings["hkdf_time"] = time.perf_counter() - start

    start = time.perf_counter()
    plaintext = aes_gcm.decrypt(aes_key, nonce, ciphertext, aad_bytes(header))
    timings["aes_decrypt_time"] = time.perf_counter() - start
    target.write_bytes(plaintext)
    digest = sha256_file(target)
    timings["total_decrypt_time"] = time.perf_counter() - total_start
    return DecryptResult(
        input_path=source,
        output_path=target,
        plaintext_sha256=digest,
        expected_plaintext_sha256=header["plaintext_sha256"],
        hash_matches=digest == header["plaintext_sha256"],
        header=header,
        timings=timings,
    )
