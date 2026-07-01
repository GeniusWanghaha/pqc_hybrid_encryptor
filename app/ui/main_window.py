from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QProgressBar,
    QStackedWidget,
    QStatusBar,
    QWidget,
)

from app import APP_AUTHOR, APP_NAME
from app.ui.attack_test_page import AttackTestPage
from app.ui.benchmark_page import BenchmarkPage
from app.ui.decrypt_page import DecryptPage
from app.ui.encrypt_page import EncryptPage
from app.ui.evidence_page import EvidencePage
from app.ui.key_manager_page import KeyManagerPage
from app.ui.log_page import LogPage
from app.ui.overview_page import OverviewPage


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.logger = logging.getLogger("ui")
        self.setWindowTitle(f"{APP_NAME} - 作者：{APP_AUTHOR}")
        self.resize(1180, 760)
        self._load_style()
        self._build_ui()

    def _load_style(self) -> None:
        qss = Path(__file__).with_name("style.qss")
        if qss.exists():
            self.setStyleSheet(qss.read_text(encoding="utf-8"))

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        outer = QHBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.nav = QListWidget()
        self.nav.setFixedWidth(190)
        self.stack = QStackedWidget()
        outer.addWidget(self.nav)
        outer.addWidget(self.stack, 1)

        self.evidence_page = EvidencePage()
        pages = [
            ("系统概览", OverviewPage()),
            ("密钥管理", KeyManagerPage(self.log, self.set_busy)),
            ("文件加密", EncryptPage(self.log, self.set_busy, self.evidence_page.update_evidence)),
            ("文件解密", DecryptPage(self.log, self.set_busy, self.evidence_page.update_evidence)),
            ("攻击测试", AttackTestPage(self.log, self.set_busy)),
            ("性能测试", BenchmarkPage(self.log, self.set_busy)),
            ("密码证据", self.evidence_page),
            ("运行日志", LogPage()),
        ]
        for title, page in pages:
            self.nav.addItem(QListWidgetItem(title))
            self.stack.addWidget(page)
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.nav.setCurrentRow(0)

        status = QStatusBar()
        self.setStatusBar(status)
        self.status_label = QLabel("就绪")
        self.progress = QProgressBar()
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        self.progress.setFixedWidth(180)
        status.addWidget(self.status_label, 1)
        status.addPermanentWidget(self.progress)
        self.log("UI 启动完成")

    def set_busy(self, busy: bool, message: str) -> None:
        self.status_label.setText(message)
        if busy:
            self.progress.setRange(0, 0)
        else:
            self.progress.setRange(0, 1)
            self.progress.setValue(0)

    def log(self, message: str) -> None:
        self.logger.info(message)
        self.status_label.setText(message if len(message) < 120 else message[:117] + "...")
