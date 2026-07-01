from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def main() -> int:
    csv_path = PROJECT_ROOT / "results" / "benchmark_results.csv"
    fig_dir = PROJECT_ROOT / "output" / "pdf" / "assets"
    fig_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(csv_path)

    colors = {
        "classic": "#6B8BA4",
        "hybrid": "#8AA07A",
        "pqc": "#C49A6C",
    }
    hatches = {
        "classic": "////",
        "hybrid": "xxxx",
        "pqc": "....",
    }
    labels = {
        "classic": "Classic",
        "hybrid": "Hybrid",
        "pqc": "PQC",
    }

    plt.rcParams.update(
        {
            "font.sans-serif": ["Noto Sans SC", "Microsoft YaHei", "SimHei", "Arial"],
            "axes.unicode_minus": False,
            "figure.facecolor": "white",
            "axes.facecolor": "#FAFAF8",
            "axes.edgecolor": "#8A8F98",
            "axes.labelcolor": "#263238",
            "xtick.color": "#263238",
            "ytick.color": "#263238",
            "grid.color": "#D6D8DA",
            "grid.linewidth": 0.7,
        }
    )

    grouped = df.groupby("mode")["total_encrypt_time"].mean().reindex(["classic", "pqc", "hybrid"])
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=180)
    bars = ax.bar(
        [labels[idx] for idx in grouped.index],
        grouped.values,
        color=[colors[idx] for idx in grouped.index],
        edgecolor="#37474F",
        linewidth=0.8,
        width=0.58,
    )
    for bar, mode in zip(bars, grouped.index):
        bar.set_hatch(hatches[mode])
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max(grouped.values) * 0.025,
            f"{bar.get_height():.4f}s",
            ha="center",
            va="bottom",
            fontsize=9,
            color="#263238",
        )
    ax.set_title("不同模式平均加密耗时对比", fontsize=13, pad=12, color="#263238")
    ax.set_ylabel("平均加密耗时 / 秒", fontsize=10)
    ax.set_xlabel("加密模式", fontsize=10)
    ax.grid(axis="y", linestyle="--", alpha=0.85)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.margins(y=0.18)
    fig.tight_layout()
    fig.savefig(fig_dir / "paper_encryption_time_by_mode.png", bbox_inches="tight")
    plt.close(fig)

    grouped2 = df.groupby(["file_size", "mode"])["total_encrypt_time"].mean().reset_index()
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=180)
    markers = {"classic": "o", "pqc": "s", "hybrid": "^"}
    linestyles = {"classic": "-", "pqc": "--", "hybrid": "-."}
    for mode in ["classic", "pqc", "hybrid"]:
        part = grouped2[grouped2["mode"] == mode].sort_values("file_size")
        ax.plot(
            part["file_size"],
            part["total_encrypt_time"],
            marker=markers[mode],
            linestyle=linestyles[mode],
            linewidth=1.8,
            markersize=6,
            label=labels[mode],
            color=colors[mode],
            markeredgecolor="#37474F",
            markeredgewidth=0.7,
        )
    ax.set_xscale("log")
    ax.set_title("不同文件大小下总加密耗时变化", fontsize=13, pad=12, color="#263238")
    ax.set_xlabel("文件大小 / bytes（对数坐标）", fontsize=10)
    ax.set_ylabel("平均总加密耗时 / 秒", fontsize=10)
    ax.grid(True, which="major", linestyle="--", alpha=0.85)
    ax.legend(frameon=True, edgecolor="#B0B7C3", facecolor="white")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(fig_dir / "paper_total_time_by_file_size.png", bbox_inches="tight")
    plt.close(fig)

    print(fig_dir / "paper_encryption_time_by_mode.png")
    print(fig_dir / "paper_total_time_by_file_size.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
