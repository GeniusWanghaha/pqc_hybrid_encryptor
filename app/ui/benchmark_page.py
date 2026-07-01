from __future__ import annotations

from typing import Callable

from PySide6.QtWidgets import QGroupBox, QLabel, QMessageBox, QPushButton, QSpinBox, QVBoxLayout, QWidget

from app.services.benchmark_service import run_benchmark, summarize_benchmark
from app.ui.common import page_header, readonly_text, set_json


class BenchmarkPage(QWidget):
    def __init__(self, log: Callable[[str], None], set_busy: Callable[[bool, str], None], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.log = log
        self.set_busy = set_busy
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        header, _ = page_header("性能测试", "测试 1KB、100KB、1MB、10MB 文件在不同模式和参数集下的加解密耗时。")
        root.addWidget(header)
        box = QGroupBox("Benchmark")
        layout = QVBoxLayout(box)
        self.repeats = QSpinBox()
        self.repeats.setRange(1, 20)
        self.repeats.setValue(5)
        layout.addWidget(QLabel("每组重复次数"))
        layout.addWidget(self.repeats)
        self.run_btn = QPushButton("运行完整 benchmark")
        self.run_btn.clicked.connect(self.run_benchmark)
        self.result = readonly_text(320)
        layout.addWidget(self.run_btn)
        layout.addWidget(self.result)
        root.addWidget(box, 1)

    def run_benchmark(self) -> None:
        try:
            self.set_busy(True, "正在运行 benchmark...")
            rows, figures = run_benchmark("results/benchmark_results.csv", repeats=self.repeats.value())
            summary = summarize_benchmark("results/benchmark_results.csv")
            set_json(
                self.result,
                {
                    "csv": "results/benchmark_results.csv",
                    "rows": len(rows),
                    "figures": [str(path) for path in figures],
                    "summary": summary,
                },
            )
            self.log(f"benchmark 完成：{len(rows)} 行结果")
            QMessageBox.information(self, "Benchmark 完成", "CSV 和图表已生成到 results/。")
        except Exception as exc:
            self.log(f"benchmark 失败：{type(exc).__name__}: {exc}")
            QMessageBox.critical(self, "Benchmark 失败", str(exc))
        finally:
            self.set_busy(False, "就绪")
