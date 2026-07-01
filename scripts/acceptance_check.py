from __future__ import annotations

import csv
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.crypto.errors import AuthenticationFailedError, EnvelopeFormatError, PrivateKeyPasswordError, UnsupportedAlgorithmError
from app.crypto.file_format import read_envelope
from app.crypto.hashes import sha256_file
from app.crypto.key_store import export_key_bundle, load_private_key, load_public_key
from app.crypto.mlkem_provider import SUPPORTED_KEMS, provider_status
from app.services.attack_service import run_attack_tests
from app.services.benchmark_service import run_benchmark
from app.services.decrypt_service import decrypt_file
from app.services.encrypt_service import encrypt_file


@dataclass
class CheckResult:
    area: str
    item: str
    passed: bool
    detail: str


def run_check(area: str, item: str, fn, results: list[CheckResult]) -> None:
    try:
        detail = fn()
        results.append(CheckResult(area, item, True, str(detail or "PASS")))
    except Exception as exc:
        results.append(CheckResult(area, item, False, f"{type(exc).__name__}: {exc}"))


def expect_exception(fn, expected: tuple[type[BaseException], ...]) -> str:
    try:
        fn()
    except expected as exc:
        return type(exc).__name__
    raise AssertionError("Operation unexpectedly succeeded.")


def run_cli(*args: str) -> str:
    completed = subprocess.run(
        [sys.executable, "main.py", *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=180,
        check=True,
    )
    return completed.stdout.strip().splitlines()[-1] if completed.stdout.strip() else "OK"


def write_results(results: list[CheckResult], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["area", "item", "passed", "detail"])
        writer.writeheader()
        for result in results:
            writer.writerow(asdict(result))


def main() -> int:
    results: list[CheckResult] = []
    output = Path("results/acceptance_results.csv")

    with tempfile.TemporaryDirectory(prefix="pqc_acceptance_") as tmp:
        tmpdir = Path(tmp)
        text_sample = Path("examples/sample_text.txt")
        binary_sample = Path("examples/sample_binary.bin")

        run_check("dependency", "ML-KEM provider status", lambda: provider_status(), results)

        bundles = {}
        for kem in SUPPORTED_KEMS:
            def make_key(kem_alg=kem):
                bundle = export_key_bundle(tmpdir / f"user_{kem_alg.replace('-', '_')}", "123456", kem_alg)
                load_public_key(bundle.public_path)
                payload = load_private_key(bundle.private_path, "123456")
                assert payload["kem_alg"] == kem_alg
                bundles[kem_alg] = bundle
                return f"fingerprint={bundle.public_key['fingerprint']}"

            run_check("key_management", f"generate/import/export {kem}", make_key, results)

        primary = bundles["ML-KEM-768"]
        for sample in [text_sample, binary_sample]:
            for mode in ["classic", "pqc", "hybrid"]:
                def roundtrip(sample_path=sample, mode_name=mode):
                    enc_path = tmpdir / f"{sample_path.stem}_{mode_name}.enc"
                    dec_path = tmpdir / f"{sample_path.stem}_{mode_name}.dec"
                    enc = encrypt_file(sample_path, primary.public_path, enc_path, mode_name, "ML-KEM-768")
                    dec = decrypt_file(enc.output_path, primary.private_path, "123456", dec_path)
                    assert sha256_file(sample_path) == sha256_file(dec.output_path)
                    assert dec.hash_matches
                    assert enc.header["mode"] == mode_name
                    return f"{sample_path.name} {mode_name} hash={dec.plaintext_sha256}"

                run_check("encrypt_decrypt", f"{sample.name} {mode}", roundtrip, results)

        for kem in SUPPORTED_KEMS:
            def kem_roundtrip(kem_alg=kem):
                bundle = bundles[kem_alg]
                enc_path = tmpdir / f"kem_{kem_alg}.enc"
                dec_path = tmpdir / f"kem_{kem_alg}.dec"
                enc = encrypt_file(text_sample, bundle.public_path, enc_path, "hybrid", kem_alg)
                dec = decrypt_file(enc.output_path, bundle.private_path, "123456", dec_path)
                assert dec.hash_matches
                assert enc.header["kem_alg"] == kem_alg
                return f"ciphertext_size={enc.output_path.stat().st_size}"

            run_check("kem_parameters", f"hybrid {kem}", kem_roundtrip, results)

        def envelope_summary():
            enc = encrypt_file(text_sample, primary.public_path, tmpdir / "envelope.enc", "hybrid", "ML-KEM-768")
            header, ciphertext = read_envelope(enc.output_path)
            assert header["aead"] == "AES-256-GCM"
            assert header["kdf"] == "HKDF-SHA256"
            assert "aad_hash" in header
            assert len(ciphertext) > 16
            return f"fields={len(header)} ciphertext={len(ciphertext)}"

        run_check("file_format", "valid envelope parse", envelope_summary, results)

        def tamper_detection():
            enc = encrypt_file(text_sample, primary.public_path, tmpdir / "tamper.enc", "hybrid", "ML-KEM-768")
            tampered = tmpdir / "tampered.enc"
            shutil.copyfile(enc.output_path, tampered)
            data = bytearray(tampered.read_bytes())
            data[-1] ^= 1
            tampered.write_bytes(bytes(data))
            return expect_exception(lambda: decrypt_file(tampered, primary.private_path, "123456", tmpdir / "tampered.dec"), (AuthenticationFailedError,))

        run_check("security_negative", "ciphertext tamper detection", tamper_detection, results)

        def wrong_key_detection():
            wrong = export_key_bundle(tmpdir / "wrong_user", "abcdef", "ML-KEM-768")
            enc = encrypt_file(text_sample, primary.public_path, tmpdir / "wrong_key.enc", "hybrid", "ML-KEM-768")
            return expect_exception(lambda: decrypt_file(enc.output_path, wrong.private_path, "abcdef", tmpdir / "wrong_key.dec"), (AuthenticationFailedError,))

        run_check("security_negative", "wrong private key detection", wrong_key_detection, results)

        def wrong_password_detection():
            enc = encrypt_file(text_sample, primary.public_path, tmpdir / "wrong_password.enc", "hybrid", "ML-KEM-768")
            return expect_exception(lambda: decrypt_file(enc.output_path, primary.private_path, "bad-password", tmpdir / "wrong_password.dec"), (PrivateKeyPasswordError,))

        run_check("security_negative", "wrong password detection", wrong_password_detection, results)

        def randomness():
            enc1 = encrypt_file(text_sample, primary.public_path, tmpdir / "random1.enc", "hybrid", "ML-KEM-768")
            enc2 = encrypt_file(text_sample, primary.public_path, tmpdir / "random2.enc", "hybrid", "ML-KEM-768")
            assert enc1.output_path.read_bytes() != enc2.output_path.read_bytes()
            return "ciphertexts differ"

        run_check("security_positive", "same file encryption randomness", randomness, results)

        run_check("attack_service", "attack-test service and CSV", lambda: f"{sum(r.passed for r in run_attack_tests(tmpdir / 'attack.csv'))}/4 passed", results)

        run_check("benchmark_service", "quick benchmark CSV and figures", lambda: f"rows={len(run_benchmark(tmpdir / 'bench.csv', repeats=1, sizes=[1024], modes=['classic','pqc','hybrid'], kems=['ML-KEM-768'])[0])}", results)

        run_check("cli", "self-check", lambda: run_cli("self-check"), results)
        run_check("cli", "keygen", lambda: run_cli("keygen", "--out", str(tmpdir / "cli_user"), "--password", "123456", "--kem", "ML-KEM-768"), results)
        run_check("cli", "encrypt", lambda: run_cli("encrypt", "--mode", "hybrid", "--pub", str(tmpdir / "cli_user_public.json"), "--in", "examples/sample_text.txt", "--out", str(tmpdir / "cli.enc")), results)
        run_check("cli", "decrypt", lambda: run_cli("decrypt", "--priv", str(tmpdir / "cli_user_private.json"), "--password", "123456", "--in", str(tmpdir / "cli.enc"), "--out", str(tmpdir / "cli.dec")), results)

        def ui_load():
            os.environ["QT_QPA_PLATFORM"] = "offscreen"
            from PySide6.QtWidgets import QApplication
            from app.ui.main_window import MainWindow

            app = QApplication.instance() or QApplication([])
            window = MainWindow()
            assert window.windowTitle() == "后量子混合文件加密系统"
            assert window.stack.count() == 8
            return ",".join(window.nav.item(i).text() for i in range(window.nav.count()))

        run_check("ui", "main window and all pages load", ui_load, results)

    write_results(results, output)
    failed = [r for r in results if not r.passed]
    print(f"acceptance_results={output}")
    print(f"total={len(results)} passed={len(results) - len(failed)} failed={len(failed)}")
    for result in results:
        mark = "PASS" if result.passed else "FAIL"
        print(f"{mark} [{result.area}] {result.item} - {result.detail}")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
