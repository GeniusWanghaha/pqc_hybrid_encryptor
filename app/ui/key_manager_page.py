from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.crypto.key_store import export_key_bundle, load_json, load_private_key, load_public_key
from app.crypto.mlkem_provider import SUPPORTED_KEMS
from app.ui.common import page_header, readonly_text, set_json


class KeyManagerPage(QWidget):
    def __init__(
        self,
        log: Callable[[str], None],
        set_busy: Callable[[bool, str], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.log = log
        self.set_busy = set_busy
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        header, _ = page_header(
            "密钥管理",
            "生成接收方 X25519 与 ML-KEM 长期密钥，导入导出公钥包和口令保护的私钥包。",
        )
        root.addWidget(header)

        box = QGroupBox("生成与导出")
        form = QFormLayout(box)
        self.kem_combo = QComboBox()
        self.kem_combo.addItems(SUPPORTED_KEMS)
        self.out_prefix = QLineEdit("results/user1")
        self.password = QLineEdit("123456")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        pick_prefix = QPushButton("选择目录")
        pick_prefix.clicked.connect(self._choose_prefix)
        prefix_row = QHBoxLayout()
        prefix_row.addWidget(self.out_prefix, 1)
        prefix_row.addWidget(pick_prefix)
        self.generate_btn = QPushButton("生成接收方密钥对")
        self.generate_btn.clicked.connect(self.generate_keys)
        form.addRow("ML-KEM 参数集", self.kem_combo)
        form.addRow("输出前缀", prefix_row)
        form.addRow("私钥口令", self.password)
        form.addRow("", self.generate_btn)
        root.addWidget(box)

        import_box = QGroupBox("导入与检查")
        import_layout = QVBoxLayout(import_box)
        row = QHBoxLayout()
        self.import_pub_btn = QPushButton("导入公钥包")
        self.import_priv_btn = QPushButton("导入私钥包")
        self.import_pub_btn.clicked.connect(self.import_public_key)
        self.import_priv_btn.clicked.connect(self.import_private_key)
        row.addWidget(self.import_pub_btn)
        row.addWidget(self.import_priv_btn)
        row.addStretch(1)
        import_layout.addLayout(row)
        self.result_box = readonly_text(240)
        import_layout.addWidget(self.result_box)
        root.addWidget(import_box, 1)

    def _choose_prefix(self) -> None:
        directory = QFileDialog.getExistingDirectory(self, "选择密钥输出目录", "results")
        if directory:
            self.out_prefix.setText(str(Path(directory) / "user1"))

    def generate_keys(self) -> None:
        try:
            self.set_busy(True, "正在生成密钥...")
            result = export_key_bundle(self.out_prefix.text().strip(), self.password.text(), self.kem_combo.currentText())
            summary = {
                "public_key_path": str(result.public_path),
                "private_key_path": str(result.private_path),
                "kem_alg": result.public_key["kem_alg"],
                "fingerprint": result.public_key["fingerprint"],
                "private_key_protection": "scrypt + AES-GCM",
            }
            set_json(self.result_box, summary)
            self.log(f"密钥生成完成：{result.public_path} / {result.private_path}")
            QMessageBox.information(self, "成功", "密钥生成完成，私钥已使用口令加密保存。")
        except Exception as exc:
            self.log(f"密钥生成失败：{type(exc).__name__}: {exc}")
            QMessageBox.critical(self, "失败", str(exc))
        finally:
            self.set_busy(False, "就绪")

    def import_public_key(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "导入公钥包", "results", "JSON files (*.json);;All files (*.*)")
        if not path:
            return
        try:
            public_key = load_public_key(path)
            set_json(self.result_box, {"path": path, "public_key": public_key})
            self.log(f"公钥包导入成功：{path}")
        except Exception as exc:
            self.log(f"公钥包导入失败：{type(exc).__name__}: {exc}")
            QMessageBox.critical(self, "导入失败", str(exc))

    def import_private_key(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "导入私钥包", "results", "JSON files (*.json);;All files (*.*)")
        if not path:
            return
        password, ok = self._password_dialog()
        if not ok:
            return
        try:
            encrypted = load_json(path)
            payload = load_private_key(path, password)
            summary = {
                "path": path,
                "wrapper": {k: v for k, v in encrypted.items() if k != "ciphertext_b64"},
                "kem_alg": payload["kem_alg"],
                "public_fingerprint": payload["public_fingerprint"],
                "private_payload_loaded": True,
            }
            set_json(self.result_box, summary)
            self.log(f"私钥包导入成功：{path}")
        except Exception as exc:
            self.log(f"私钥包导入失败：{type(exc).__name__}: {exc}")
            QMessageBox.critical(self, "导入失败", str(exc))

    def _password_dialog(self) -> tuple[str, bool]:
        from PySide6.QtWidgets import QInputDialog

        password, ok = QInputDialog.getText(self, "私钥口令", "请输入私钥口令：", QLineEdit.EchoMode.Password)
        return password, ok
