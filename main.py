from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from app.crypto.errors import CryptoError
from app.crypto.hashes import sha256_file
from app.crypto.key_store import export_key_bundle
from app.crypto.mlkem_provider import SUPPORTED_KEMS, get_provider, provider_status
from app.services.attack_service import run_attack_tests
from app.services.benchmark_service import run_benchmark, summarize_benchmark
from app.services.decrypt_service import decrypt_file
from app.services.encrypt_service import encrypt_file
from app.utils.logging_config import configure_logging


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="PQC hybrid file encryptor")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("keygen", help="Generate receiver key package")
    p.add_argument("--out", required=True, help="Output prefix, e.g. keys/user1")
    p.add_argument("--password", default="123456", help="Private key password")
    p.add_argument("--kem", default="ML-KEM-768", choices=SUPPORTED_KEMS)

    p = sub.add_parser("encrypt", help="Encrypt a file")
    p.add_argument("--mode", required=True, choices=["classic", "pqc", "hybrid", "Classic", "PQC", "Hybrid"])
    p.add_argument("--pub", required=True, help="Receiver public key JSON")
    p.add_argument("--in", dest="input", required=True, help="Input plaintext file")
    p.add_argument("--out", required=True, help="Output envelope file")
    p.add_argument("--kem", default=None, choices=SUPPORTED_KEMS)

    p = sub.add_parser("decrypt", help="Decrypt a file")
    p.add_argument("--priv", required=True, help="Receiver private key JSON")
    p.add_argument("--password", required=True, help="Private key password")
    p.add_argument("--in", dest="input", required=True, help="Input envelope file")
    p.add_argument("--out", required=True, help="Output plaintext file")

    p = sub.add_parser("attack-test", help="Run attack tests")
    p.add_argument("--out", default="results/attack_test_results.csv")

    p = sub.add_parser("benchmark", help="Run benchmark")
    p.add_argument("--out", default="results/benchmark_results.csv")
    p.add_argument("--repeats", type=int, default=5)

    sub.add_parser("self-check", help="Check dependencies and run a small encrypt/decrypt round trip")
    return parser


def cmd_keygen(args: argparse.Namespace) -> int:
    result = export_key_bundle(args.out, args.password, args.kem)
    print(f"public_key={result.public_path}")
    print(f"private_key={result.private_path}")
    print(f"fingerprint={result.public_key['fingerprint']}")
    return 0


def cmd_encrypt(args: argparse.Namespace) -> int:
    result = encrypt_file(args.input, args.pub, args.out, args.mode, args.kem)
    print(f"encrypted={result.output_path}")
    print(f"plaintext_sha256={result.plaintext_sha256}")
    print(f"ciphertext_sha256={result.ciphertext_sha256}")
    print(f"mode={result.header['mode']}")
    print(f"kem_alg={result.header['kem_alg']}")
    print(f"total_encrypt_time={result.timings['total_encrypt_time']:.6f}")
    return 0


def cmd_decrypt(args: argparse.Namespace) -> int:
    result = decrypt_file(args.input, args.priv, args.password, args.out)
    print(f"decrypted={result.output_path}")
    print(f"plaintext_sha256={result.plaintext_sha256}")
    print(f"hash_matches={result.hash_matches}")
    print(f"total_decrypt_time={result.timings['total_decrypt_time']:.6f}")
    return 0


def cmd_attack_test(args: argparse.Namespace) -> int:
    rows = run_attack_tests(args.out)
    for row in rows:
        print(f"{row.test_name}: {'PASS' if row.passed else 'FAIL'} - {row.detail}")
    print(f"attack_results={args.out}")
    return 0 if all(row.passed for row in rows) else 1


def cmd_benchmark(args: argparse.Namespace) -> int:
    rows, figures = run_benchmark(args.out, repeats=args.repeats)
    summary = summarize_benchmark(args.out)
    print(f"benchmark_rows={len(rows)}")
    print(f"benchmark_csv={args.out}")
    for figure in figures:
        print(f"figure={figure}")
    print("summary=" + json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0


def cmd_self_check() -> int:
    status = provider_status()
    provider = get_provider()
    print(f"python={sys.version.split()[0]}")
    print(f"mlkem_provider={status.name}")
    print(f"provider_detail={status.detail}")
    print(f"educational_fallback={status.educational_fallback}")
    work = Path("results") / "self_check"
    work.mkdir(parents=True, exist_ok=True)
    sample = Path("examples") / "sample_text.txt"
    if not sample.exists():
        sample.parent.mkdir(parents=True, exist_ok=True)
        sample.write_text("PQC hybrid encryptor self-check sample.\n", encoding="utf-8")
    bundle = export_key_bundle(work / "self_user", "123456", "ML-KEM-768")
    enc = encrypt_file(sample, bundle.public_path, work / "sample.enc", "hybrid", "ML-KEM-768")
    dec = decrypt_file(enc.output_path, bundle.private_path, "123456", work / "sample.dec.txt")
    ok = sha256_file(sample) == dec.plaintext_sha256 and dec.hash_matches
    print(f"roundtrip={'PASS' if ok else 'FAIL'}")
    print(f"sample_sha256={dec.plaintext_sha256}")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    configure_logging()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "keygen":
            return cmd_keygen(args)
        if args.command == "encrypt":
            return cmd_encrypt(args)
        if args.command == "decrypt":
            return cmd_decrypt(args)
        if args.command == "attack-test":
            return cmd_attack_test(args)
        if args.command == "benchmark":
            return cmd_benchmark(args)
        if args.command == "self-check":
            return cmd_self_check()
    except CryptoError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"UNEXPECTED ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 3
    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
