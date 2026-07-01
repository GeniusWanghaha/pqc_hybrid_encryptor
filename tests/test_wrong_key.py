from __future__ import annotations

from pathlib import Path

import pytest

from app.crypto.errors import AuthenticationFailedError, PrivateKeyPasswordError
from app.crypto.key_store import export_key_bundle
from app.services.decrypt_service import decrypt_file
from app.services.encrypt_service import encrypt_file


def test_wrong_private_key_fails(tmp_path: Path) -> None:
    sample = Path("examples/sample_text.txt")
    good = export_key_bundle(tmp_path / "good", "123456", "ML-KEM-768")
    wrong = export_key_bundle(tmp_path / "wrong", "abcdef", "ML-KEM-768")
    enc = encrypt_file(sample, good.public_path, tmp_path / "sample.enc", "hybrid", "ML-KEM-768")
    with pytest.raises(AuthenticationFailedError):
        decrypt_file(enc.output_path, wrong.private_path, "abcdef", tmp_path / "out.txt")


def test_wrong_private_key_password_fails(tmp_path: Path) -> None:
    sample = Path("examples/sample_text.txt")
    bundle = export_key_bundle(tmp_path / "user", "123456", "ML-KEM-768")
    enc = encrypt_file(sample, bundle.public_path, tmp_path / "sample.enc", "hybrid", "ML-KEM-768")
    with pytest.raises(PrivateKeyPasswordError):
        decrypt_file(enc.output_path, bundle.private_path, "bad", tmp_path / "out.txt")
