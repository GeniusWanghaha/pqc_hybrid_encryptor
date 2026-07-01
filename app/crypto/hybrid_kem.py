from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from app.crypto.errors import EnvelopeFormatError, UnsupportedAlgorithmError
from app.crypto.file_format import b64d, b64e
from app.crypto.mlkem_provider import get_provider, normalize_kem_alg
from app.crypto.x25519_kem import decapsulate as x25519_decapsulate
from app.crypto.x25519_kem import encapsulate as x25519_encapsulate

SUPPORTED_MODES = ("classic", "pqc", "hybrid")


@dataclass(frozen=True)
class KEMResult:
    shared_material: bytes
    header_fields: dict[str, Any] = field(default_factory=dict)
    timings: dict[str, float] = field(default_factory=dict)


def normalize_mode(mode: str) -> str:
    normalized = mode.lower()
    if normalized not in SUPPORTED_MODES:
        raise UnsupportedAlgorithmError(f"Unsupported encryption mode: {mode}")
    return normalized


def encapsulate(public_key: dict[str, Any], mode: str, kem_alg: str | None = None) -> KEMResult:
    selected_mode = normalize_mode(mode)
    selected_kem = normalize_kem_alg(kem_alg or public_key["kem_alg"])
    shared_parts: list[bytes] = []
    header_fields: dict[str, Any] = {}
    timings: dict[str, float] = {"x25519_time": 0.0, "mlkem_time": 0.0, "encapsulation_time": 0.0}
    start_total = time.perf_counter()

    if selected_mode in ("classic", "hybrid"):
        start = time.perf_counter()
        ephemeral_public, shared_x25519 = x25519_encapsulate(b64d(public_key["x25519_public_b64"], "x25519 public key"))
        timings["x25519_time"] = time.perf_counter() - start
        header_fields["x25519_ephemeral_public_b64"] = b64e(ephemeral_public)
        shared_parts.append(shared_x25519)

    if selected_mode in ("pqc", "hybrid"):
        start = time.perf_counter()
        mlkem_ciphertext, shared_mlkem = get_provider().encapsulate(
            selected_kem,
            b64d(public_key["mlkem_public_b64"], "ML-KEM public key"),
        )
        timings["mlkem_time"] = time.perf_counter() - start
        header_fields["mlkem_ciphertext_b64"] = b64e(mlkem_ciphertext)
        shared_parts.append(shared_mlkem)

    timings["encapsulation_time"] = time.perf_counter() - start_total
    return KEMResult(shared_material=b"".join(shared_parts), header_fields=header_fields, timings=timings)


def decapsulate(private_key: dict[str, Any], header: dict[str, Any]) -> KEMResult:
    selected_mode = normalize_mode(header["mode"])
    selected_kem = normalize_kem_alg(header["kem_alg"])
    shared_parts: list[bytes] = []
    timings: dict[str, float] = {"x25519_time": 0.0, "mlkem_time": 0.0, "decapsulation_time": 0.0}
    start_total = time.perf_counter()

    if selected_mode in ("classic", "hybrid"):
        if "x25519_ephemeral_public_b64" not in header:
            raise EnvelopeFormatError("Missing X25519 ephemeral public key.")
        start = time.perf_counter()
        shared_x25519 = x25519_decapsulate(
            b64d(private_key["x25519_private_b64"], "x25519 private key"),
            b64d(header["x25519_ephemeral_public_b64"], "x25519 ephemeral public key"),
        )
        timings["x25519_time"] = time.perf_counter() - start
        shared_parts.append(shared_x25519)

    if selected_mode in ("pqc", "hybrid"):
        if "mlkem_ciphertext_b64" not in header:
            raise EnvelopeFormatError("Missing ML-KEM ciphertext.")
        start = time.perf_counter()
        shared_mlkem = get_provider().decapsulate(
            selected_kem,
            b64d(private_key["mlkem_private_b64"], "ML-KEM private key"),
            b64d(header["mlkem_ciphertext_b64"], "ML-KEM ciphertext"),
        )
        timings["mlkem_time"] = time.perf_counter() - start
        shared_parts.append(shared_mlkem)

    timings["decapsulation_time"] = time.perf_counter() - start_total
    return KEMResult(shared_material=b"".join(shared_parts), timings=timings)
