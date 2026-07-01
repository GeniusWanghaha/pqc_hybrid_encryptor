from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from app.crypto.hashes import sha256_file


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "main.py", *args],
        cwd=Path.cwd(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
        check=True,
    )


def test_cli_keygen_encrypt_decrypt_self_check(tmp_path: Path) -> None:
    prefix = tmp_path / "cli_user"
    enc = tmp_path / "cli.enc"
    dec = tmp_path / "cli.dec.txt"
    run_cli("self-check")
    run_cli("keygen", "--out", str(prefix), "--password", "123456", "--kem", "ML-KEM-768")
    run_cli(
        "encrypt",
        "--mode",
        "hybrid",
        "--pub",
        str(prefix) + "_public.json",
        "--in",
        "examples/sample_text.txt",
        "--out",
        str(enc),
    )
    run_cli(
        "decrypt",
        "--priv",
        str(prefix) + "_private.json",
        "--password",
        "123456",
        "--in",
        str(enc),
        "--out",
        str(dec),
    )
    assert sha256_file("examples/sample_text.txt") == sha256_file(dec)
