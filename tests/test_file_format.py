from __future__ import annotations

import json
import struct
from pathlib import Path

import pytest

from app.crypto.errors import EnvelopeFormatError, UnsupportedAlgorithmError
from app.crypto.file_format import MAGIC, canonical_json_bytes, read_envelope
from app.crypto.key_store import export_key_bundle
from app.services.encrypt_service import encrypt_file


def test_bad_magic_fails(tmp_path: Path) -> None:
    bad = tmp_path / "bad.enc"
    bad.write_bytes(b"BADBAD" + b"\x00\x00\x00\x02{}")
    with pytest.raises(EnvelopeFormatError):
        read_envelope(bad)


def test_header_missing_field_fails(tmp_path: Path) -> None:
    header = {"version": "1.0"}
    header_bytes = canonical_json_bytes(header)
    bad = tmp_path / "missing.enc"
    bad.write_bytes(MAGIC + struct.pack(">I", len(header_bytes)) + header_bytes + b"abc")
    with pytest.raises(EnvelopeFormatError):
        read_envelope(bad)


def test_unsupported_version_fails(tmp_path: Path) -> None:
    sample = Path("examples/sample_text.txt")
    bundle = export_key_bundle(tmp_path / "user", "123456", "ML-KEM-768")
    enc = encrypt_file(sample, bundle.public_path, tmp_path / "sample.enc", "hybrid", "ML-KEM-768")
    data = enc.output_path.read_bytes()
    offset = len(MAGIC)
    header_len = struct.unpack(">I", data[offset : offset + 4])[0]
    header_start = offset + 4
    header = json.loads(data[header_start : header_start + header_len].decode("utf-8"))
    header["version"] = "9.9"
    header_bytes = canonical_json_bytes(header)
    bad = tmp_path / "version.enc"
    bad.write_bytes(MAGIC + struct.pack(">I", len(header_bytes)) + header_bytes + data[header_start + header_len :])
    with pytest.raises(UnsupportedAlgorithmError):
        read_envelope(bad)
