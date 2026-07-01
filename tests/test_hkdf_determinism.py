from __future__ import annotations

from app.crypto.hkdf import derive_aes_key


def test_hkdf_determinism_and_context_binding() -> None:
    shared = b"a" * 32 + b"b" * 32
    salt = b"s" * 32
    k1 = derive_aes_key(shared, salt, "hybrid", "ML-KEM-768")
    k2 = derive_aes_key(shared, salt, "hybrid", "ML-KEM-768")
    k3 = derive_aes_key(shared, salt, "pqc", "ML-KEM-768")
    assert k1 == k2
    assert k1 != k3
    assert len(k1) == 32
