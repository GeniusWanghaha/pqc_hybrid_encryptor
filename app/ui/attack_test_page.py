from __future__ import annotations

from typing import Callable

from PySide6.QtWidgets import QGroupBox, QMessageBox, QPushButton, QVBoxLayout, QWidget

from app.services.attack_service import run_attack_tests
from app.ui.common import page_header, readonly_text, set_json


class AttackTestPage(QWidget):
    def __init__(self, log: Callable[[str], None], set_busy: Callable[[bool, str], None], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.log = log
        self.set_busy = set_busy
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        header, _ = page_header("攻击测试", "执行篡改检测、错误私钥、错误口令和多次加密随机性测试，并导出 CSV。")
        root.addWidget(header)
        box = QGroupBox("测试")
        layout = QVBoxLayout(box)
        self.run_btn = QPushButton("一键执行攻击测试")
        self.run_btn.clicked.connect(self.run_tests)
        self.result = readonly_text(320)
        layout.addWidget(self.run_btn)
        layout.addWidget(self.result)
        root.addWidget(box, 1)

    def run_tests(self) -> None:
        try:
            self.set_busy(True, "正在执行攻击测试...")
            rows = run_attack_tests("results/attack_test_results.csv")
            set_json(self.result, [row.__dict__ for row in rows])
            ok = all(row.passed for row in rows)
            self.log("攻击测试完成：" + ("全部通过" if ok else "存在失败项"))
            QMessageBox.information(self, "攻击测试完成", "全部测试通过，结果已导出到 results/attack_test_results.csv。" if ok else "存在未通过测试，请查看结果。")
        except Exception as exc:
            self.log(f"攻击测试失败：{type(exc).__name__}: {exc}")
            QMessageBox.critical(self, "攻击测试失败", str(exc))
        finally:
            self.set_busy(False, "就绪")
