from __future__ import annotations

from typing import Callable

from PySide6.QtWidgets import QComboBox, QFormLayout, QGroupBox, QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget

from app.crypto.mlkem_provider import SUPPORTED_KEMS
from app.services.encrypt_service import encrypt_file
from app.ui.common import file_picker, page_header, path_row, readonly_text, set_json


class EncryptPage(QWidget):
    def __init__(
        self,
        log: Callable[[str], None],
        set_busy: Callable[[bool, str], None],
        set_evidence: Callable[[dict, dict], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.log = log
        self.set_busy = set_busy
        self.set_evidence = set_evidence
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        header, _ = page_header("文件加密", "选择待加密文件、接收方公钥包和模式，生成带 envelope header 的认证密文。")
        root.addWidget(header)

        box = QGroupBox("输入")
        layout = QVBoxLayout(box)
        self.input_path = QLineEdit("examples/sample_text.txt")
        self.public_path = QLineEdit("results/demo_user_public.json")
        self.output_path = QLineEdit("results/sample_text.enc")
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["classic", "pqc", "hybrid"])
        self.kem_combo = QComboBox()
        self.kem_combo.addItems(SUPPORTED_KEMS)
        layout.addLayout(path_row("待加密文件", self.input_path, file_picker(self.input_path, "选择待加密文件")))
        layout.addLayout(path_row("接收方公钥", self.public_path, file_picker(self.public_path, "选择公钥包", filter_text="JSON files (*.json)")))
        layout.addLayout(path_row("输出密文", self.output_path, file_picker(self.output_path, "选择输出密文", save=True)))
        form = QFormLayout()
        form.addRow("加密模式", self.mode_combo)
        form.addRow("ML-KEM 参数集", self.kem_combo)
        layout.addLayout(form)
        self.encrypt_btn = QPushButton("加密")
        self.encrypt_btn.clicked.connect(self.run_encrypt)
        layout.addWidget(self.encrypt_btn)
        root.addWidget(box)

        result_box = QGroupBox("结果")
        result_layout = QVBoxLayout(result_box)
        self.result = readonly_text(260)
        result_layout.addWidget(self.result)
        root.addWidget(result_box, 1)

    def run_encrypt(self) -> None:
        try:
            self.set_busy(True, "正在加密...")
            result = encrypt_file(
                self.input_path.text().strip(),
                self.public_path.text().strip(),
                self.output_path.text().strip(),
                self.mode_combo.currentText(),
                self.kem_combo.currentText(),
            )
            summary = {
                "input": str(result.input_path),
                "output": str(result.output_path),
                "plaintext_sha256": result.plaintext_sha256,
                "ciphertext_sha256": result.ciphertext_sha256,
                "total_encrypt_time": result.timings.get("total_encrypt_time"),
                "envelope": result.header,
            }
            set_json(self.result, summary)
            self.set_evidence(result.header, {"last_operation": "encrypt", "plaintext_sha256": result.plaintext_sha256})
            self.log(f"文件加密成功：{result.output_path}")
            QMessageBox.information(self, "加密成功", "文件加密完成。")
        except Exception as exc:
            self.log(f"文件加密失败：{type(exc).__name__}: {exc}")
            QMessageBox.critical(self, "加密失败", str(exc))
        finally:
            self.set_busy(False, "就绪")
