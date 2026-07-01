from __future__ import annotations

import csv
import os
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from app.crypto.key_store import export_key_bundle
from app.services.decrypt_service import decrypt_file
from app.services.encrypt_service import encrypt_file
from app.utils.paths import figures_dir, results_dir

DEFAULT_SIZES = [1024, 100 * 1024, 1024 * 1024, 10 * 1024 * 1024]
DEFAULT_MODES = ["classic", "pqc", "hybrid"]
DEFAULT_KEMS = ["ML-KEM-512", "ML-KEM-768", "ML-KEM-1024"]


@dataclass
class BenchmarkRow:
    file_size: int
    mode: str
    kem_alg: str
    repeat_index: int
    keygen_time: float
    encapsulation_time: float
    hkdf_time: float
    aes_encrypt_time: float
    aes_decrypt_time: float
    total_encrypt_time: float
    total_decrypt_time: float
    ciphertext_size: int


def _make_file(path: Path, size: int) -> None:
    path.write_bytes(os.urandom(size))


def run_benchmark(
    output_csv: str | Path | None = None,
    repeats: int = 5,
    sizes: list[int] | None = None,
    modes: list[str] | None = None,
    kems: list[str] | None = None,
) -> tuple[list[BenchmarkRow], list[Path]]:
    out_csv = Path(output_csv) if output_csv else results_dir() / "benchmark_results.csv"
    selected_sizes = sizes or DEFAULT_SIZES
    selected_modes = modes or DEFAULT_MODES
    selected_kems = kems or DEFAULT_KEMS
    rows: list[BenchmarkRow] = []

    with tempfile.TemporaryDirectory(prefix="pqc_bench_") as tmp:
        tmpdir = Path(tmp)
        key_cache: dict[str, tuple[Path, Path, float]] = {}
        for kem in selected_kems:
            start = time.perf_counter()
            bundle = export_key_bundle(tmpdir / f"bench_{kem.replace('-', '_')}", "123456", kem)
            key_cache[kem] = (bundle.public_path, bundle.private_path, time.perf_counter() - start)

        for size in selected_sizes:
            sample = tmpdir / f"sample_{size}.bin"
            _make_file(sample, size)
            for mode in selected_modes:
                for kem in selected_kems:
                    pub_path, priv_path, keygen_time = key_cache[kem]
                    for idx in range(1, repeats + 1):
                        enc_path = tmpdir / f"{mode}_{kem}_{size}_{idx}.enc"
                        dec_path = tmpdir / f"{mode}_{kem}_{size}_{idx}.dec"
                        enc = encrypt_file(sample, pub_path, enc_path, mode, kem)
                        dec = decrypt_file(enc_path, priv_path, "123456", dec_path)
                        rows.append(
                            BenchmarkRow(
                                file_size=size,
                                mode=mode,
                                kem_alg=kem,
                                repeat_index=idx,
                                keygen_time=keygen_time,
                                encapsulation_time=enc.timings.get("encapsulation_time", 0.0),
                                hkdf_time=enc.timings.get("hkdf_time", 0.0) + dec.timings.get("hkdf_time", 0.0),
                                aes_encrypt_time=enc.timings.get("aes_encrypt_time", 0.0),
                                aes_decrypt_time=dec.timings.get("aes_decrypt_time", 0.0),
                                total_encrypt_time=enc.timings.get("total_encrypt_time", 0.0),
                                total_decrypt_time=dec.timings.get("total_decrypt_time", 0.0),
                                ciphertext_size=enc_path.stat().st_size,
                            )
                        )

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(BenchmarkRow.__dataclass_fields__.keys()))
        writer.writeheader()
        for row in rows:
            writer.writerow(asdict(row))
    figures = generate_benchmark_figures(out_csv)
    return rows, figures


def generate_benchmark_figures(csv_path: str | Path) -> list[Path]:
    df = pd.read_csv(csv_path)
    fig_dir = figures_dir()
    paths: list[Path] = []

    plt.figure(figsize=(9, 5))
    grouped = df.groupby("mode")["total_encrypt_time"].mean().sort_index()
    grouped.plot(kind="bar", color=["#2E86AB", "#F18F01", "#5B8E7D"])
    plt.title("Average Encryption Time by Mode")
    plt.ylabel("Seconds")
    plt.xlabel("Mode")
    plt.tight_layout()
    p1 = fig_dir / "encryption_time_by_mode.png"
    plt.savefig(p1, dpi=160)
    plt.close()
    paths.append(p1)

    plt.figure(figsize=(9, 5))
    grouped2 = df.groupby(["file_size", "mode"])["total_encrypt_time"].mean().reset_index()
    for mode, part in grouped2.groupby("mode"):
        plt.plot(part["file_size"], part["total_encrypt_time"], marker="o", label=mode)
    plt.xscale("log")
    plt.title("Total Encryption Time by File Size")
    plt.xlabel("File size (bytes, log scale)")
    plt.ylabel("Seconds")
    plt.legend()
    plt.tight_layout()
    p2 = fig_dir / "total_time_by_file_size.png"
    plt.savefig(p2, dpi=160)
    plt.close()
    paths.append(p2)
    return paths


def summarize_benchmark(csv_path: str | Path) -> dict[str, float]:
    df = pd.read_csv(csv_path)
    return {
        "rows": float(len(df)),
        "avg_encrypt_time": float(df["total_encrypt_time"].mean()),
        "avg_decrypt_time": float(df["total_decrypt_time"].mean()),
        "max_ciphertext_size": float(df["ciphertext_size"].max()),
    }
