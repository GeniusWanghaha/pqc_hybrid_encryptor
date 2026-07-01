from __future__ import annotations

import csv
import os
import shutil
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

from app.crypto.errors import AuthenticationFailedError, PrivateKeyPasswordError
from app.crypto.hashes import sha256_file
from app.crypto.key_store import export_key_bundle
from app.services.decrypt_service import decrypt_file
from app.services.encrypt_service import encrypt_file
from app.utils.paths import results_dir


@dataclass
class AttackTestResult:
    test_name: str
    passed: bool
    detail: str


def _write_results(rows: list[AttackTestResult], output_csv: Path) -> Path:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["test_name", "passed", "detail"])
        writer.writeheader()
        for row in rows:
            writer.writerow(asdict(row))
    return output_csv


def _expect_failure(test_name: str, func: Callable[[], object], expected: tuple[type[BaseException], ...]) -> AttackTestResult:
    try:
        func()
    except expected as exc:
        return AttackTestResult(test_name, True, type(exc).__name__)
    except Exception as exc:
        return AttackTestResult(test_name, False, f"Unexpected exception: {type(exc).__name__}: {exc}")
    return AttackTestResult(test_name, False, "Operation unexpectedly succeeded.")


def run_attack_tests(output_csv: str | Path | None = None) -> list[AttackTestResult]:
    out_csv = Path(output_csv) if output_csv else results_dir() / "attack_test_results.csv"
    rows: list[AttackTestResult] = []
    with tempfile.TemporaryDirectory(prefix="pqc_attack_") as tmp:
        tmpdir = Path(tmp)
        sample = tmpdir / "sample.txt"
        sample.write_text("attack test sample\n" * 64, encoding="utf-8")
        good = export_key_bundle(tmpdir / "good", "123456", "ML-KEM-768")
        wrong = export_key_bundle(tmpdir / "wrong", "abcdef", "ML-KEM-768")
        enc_path = tmpdir / "sample.enc"
        encrypt_file(sample, good.public_path, enc_path, "hybrid", "ML-KEM-768")

        tampered = tmpdir / "tampered.enc"
        shutil.copyfile(enc_path, tampered)
        data = bytearray(tampered.read_bytes())
        data[-1] ^= 0x01
        tampered.write_bytes(bytes(data))
        rows.append(
            _expect_failure(
                "ciphertext_tamper_detection",
                lambda: decrypt_file(tampered, good.private_path, "123456", tmpdir / "tampered.dec"),
                (AuthenticationFailedError,),
            )
        )

        rows.append(
            _expect_failure(
                "wrong_private_key_detection",
                lambda: decrypt_file(enc_path, wrong.private_path, "abcdef", tmpdir / "wrong_key.dec"),
                (AuthenticationFailedError,),
            )
        )

        rows.append(
            _expect_failure(
                "wrong_password_detection",
                lambda: decrypt_file(enc_path, good.private_path, "bad-password", tmpdir / "wrong_password.dec"),
                (PrivateKeyPasswordError,),
            )
        )

        enc_a = tmpdir / "random_a.enc"
        enc_b = tmpdir / "random_b.enc"
        dec_a = tmpdir / "random_a.dec"
        dec_b = tmpdir / "random_b.dec"
        encrypt_file(sample, good.public_path, enc_a, "hybrid", "ML-KEM-768")
        encrypt_file(sample, good.public_path, enc_b, "hybrid", "ML-KEM-768")
        decrypt_file(enc_a, good.private_path, "123456", dec_a)
        decrypt_file(enc_b, good.private_path, "123456", dec_b)
        random_ok = enc_a.read_bytes() != enc_b.read_bytes() and sha256_file(sample) == sha256_file(dec_a) == sha256_file(dec_b)
        rows.append(
            AttackTestResult(
                "same_file_randomness",
                random_ok,
                "Ciphertexts differ and both decrypt correctly." if random_ok else "Randomness or decrypt check failed.",
            )
        )

    _write_results(rows, out_csv)
    return rows
