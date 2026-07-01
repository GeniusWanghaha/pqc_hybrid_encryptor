from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtWidgets import QFileDialog, QGroupBox, QMessageBox, QPushButton, QVBoxLayout, QWidget

from app.ui.common import page_header, readonly_text
from app.utils.logging_config import get_log_path


class LogPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        header, _ = page_header("运行日志", "显示运行日志并支持导出；日志不会记录私钥、共享秘密、AES 密钥或口令。")
        root.addWidget(header)
        box = QGroupBox("日志")
        layout = QVBoxLayout(box)
        self.refresh_btn = QPushButton("刷新日志")
        self.export_btn = QPushButton("导出日志")
        self.refresh_btn.clicked.connect(self.refresh)
        self.export_btn.clicked.connect(self.export_log)
        self.log_text = readonly_text(420)
        layout.addWidget(self.refresh_btn)
        layout.addWidget(self.export_btn)
        layout.addWidget(self.log_text)
        root.addWidget(box, 1)
        self.refresh()

    def refresh(self) -> None:
        path = get_log_path()
        if path.exists():
            self.log_text.setPlainText(path.read_text(encoding="utf-8", errors="replace")[-20000:])
        else:
            self.log_text.setPlainText("暂无日志。")

    def export_log(self) -> None:
        source = get_log_path()
        path, _ = QFileDialog.getSaveFileName(self, "导出日志", "results/app_exported.log", "Log files (*.log);;All files (*.*)")
        if not path:
            return
        try:
            target = Path(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(source.read_text(encoding="utf-8", errors="replace") if source.exists() else "", encoding="utf-8")
            QMessageBox.information(self, "导出成功", f"日志已导出到：{target}")
        except Exception as exc:
            QMessageBox.critical(self, "导出失败", str(exc))
