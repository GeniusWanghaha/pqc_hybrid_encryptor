from __future__ import annotations

from pathlib import Path

import pytest

from app.crypto.errors import AuthenticationFailedError
from app.crypto.key_store import export_key_bundle
from app.services.decrypt_service import decrypt_file
from app.services.encrypt_service import encrypt_file


def test_ciphertext_tamper_detection(tmp_path: Path) -> None:
    sample = Path("examples/sample_text.txt")
    bundle = export_key_bundle(tmp_path / "user", "123456", "ML-KEM-768")
    enc = encrypt_file(sample, bundle.public_path, tmp_path / "sample.enc", "hybrid", "ML-KEM-768")
    data = bytearray(enc.output_path.read_bytes())
    data[-1] ^= 1
    tampered = tmp_path / "tampered.enc"
    tampered.write_bytes(bytes(data))
    with pytest.raises(AuthenticationFailedError):
        decrypt_file(tampered, bundle.private_path, "123456", tmp_path / "out.txt")
