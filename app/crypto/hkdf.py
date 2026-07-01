from __future__ import annotations

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app import SYSTEM_ID, VERSION

HKDF_SALT_SIZE = 32
HKDF_OUTPUT_SIZE = 32


def build_info(mode: str, kem_alg: str) -> bytes:
    return f"{SYSTEM_ID}|v={VERSION}|mode={mode.lower()}|kem={kem_alg}".encode("utf-8")


def derive_aes_key(shared_material: bytes, salt: bytes, mode: str, kem_alg: str) -> bytes:
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=HKDF_OUTPUT_SIZE,
        salt=salt,
        info=build_info(mode, kem_alg),
    )
    return hkdf.derive(shared_material)
