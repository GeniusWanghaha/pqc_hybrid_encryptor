from __future__ import annotations

from pathlib import Path

from app.crypto.hashes import sha256_file
from app.crypto.key_store import export_key_bundle
from app.services.decrypt_service import decrypt_file
from app.services.encrypt_service import encrypt_file


def test_text_roundtrip(tmp_path: Path) -> None:
    sample = Path("examples/sample_text.txt")
    bundle = export_key_bundle(tmp_path / "user", "123456", "ML-KEM-768")
    enc = encrypt_file(sample, bundle.public_path, tmp_path / "sample.enc", "hybrid", "ML-KEM-768")
    dec = decrypt_file(enc.output_path, bundle.private_path, "123456", tmp_path / "sample.dec.txt")
    assert sha256_file(sample) == sha256_file(dec.output_path)
    assert dec.hash_matches


def test_binary_roundtrip_all_modes(tmp_path: Path) -> None:
    sample = Path("examples/sample_binary.bin")
    bundle = export_key_bundle(tmp_path / "user", "123456", "ML-KEM-768")
    for mode in ["classic", "pqc", "hybrid"]:
        enc = encrypt_file(sample, bundle.public_path, tmp_path / f"{mode}.enc", mode, "ML-KEM-768")
        dec = decrypt_file(enc.output_path, bundle.private_path, "123456", tmp_path / f"{mode}.dec.bin")
        assert sha256_file(sample) == sha256_file(dec.output_path)
        assert dec.hash_matches


def test_same_file_encryption_is_random(tmp_path: Path) -> None:
    sample = Path("examples/sample_text.txt")
    bundle = export_key_bundle(tmp_path / "user", "123456", "ML-KEM-768")
    enc1 = encrypt_file(sample, bundle.public_path, tmp_path / "a.enc", "hybrid", "ML-KEM-768")
    enc2 = encrypt_file(sample, bundle.public_path, tmp_path / "b.enc", "hybrid", "ML-KEM-768")
    assert enc1.output_path.read_bytes() != enc2.output_path.read_bytes()
    dec1 = decrypt_file(enc1.output_path, bundle.private_path, "123456", tmp_path / "a.dec")
    dec2 = decrypt_file(enc2.output_path, bundle.private_path, "123456", tmp_path / "b.dec")
    assert sha256_file(sample) == dec1.plaintext_sha256 == dec2.plaintext_sha256
