from __future__ import annotations

from typing import Callable

from PySide6.QtWidgets import QFormLayout, QGroupBox, QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget

from app.services.decrypt_service import decrypt_file
from app.ui.common import file_picker, page_header, path_row, readonly_text, set_json


class DecryptPage(QWidget):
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
        header, _ = page_header("文件解密", "读取 envelope 自动识别模式与算法，认证失败时不会输出错误文件。")
        root.addWidget(header)

        box = QGroupBox("输入")
        layout = QVBoxLayout(box)
        self.input_path = QLineEdit("results/sample_text.enc")
        self.private_path = QLineEdit("results/demo_user_private.json")
        self.password = QLineEdit("123456")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.output_path = QLineEdit("results/sample_text.dec.txt")
        layout.addLayout(path_row("密文文件", self.input_path, file_picker(self.input_path, "选择密文文件")))
        layout.addLayout(path_row("私钥包", self.private_path, file_picker(self.private_path, "选择私钥包", filter_text="JSON files (*.json)")))
        layout.addLayout(path_row("输出明文", self.output_path, file_picker(self.output_path, "选择输出明文", save=True)))
        form = QFormLayout()
        form.addRow("私钥口令", self.password)
        layout.addLayout(form)
        self.decrypt_btn = QPushButton("解密")
        self.decrypt_btn.clicked.connect(self.run_decrypt)
        layout.addWidget(self.decrypt_btn)
        root.addWidget(box)

        result_box = QGroupBox("结果")
        result_layout = QVBoxLayout(result_box)
        self.result = readonly_text(260)
        result_layout.addWidget(self.result)
        root.addWidget(result_box, 1)

    def run_decrypt(self) -> None:
        try:
            self.set_busy(True, "正在解密...")
            result = decrypt_file(
                self.input_path.text().strip(),
                self.private_path.text().strip(),
                self.password.text(),
                self.output_path.text().strip(),
            )
            summary = {
                "input": str(result.input_path),
                "output": str(result.output_path),
                "decrypted_sha256": result.plaintext_sha256,
                "expected_sha256": result.expected_plaintext_sha256,
                "hash_matches": result.hash_matches,
                "mode": result.header["mode"],
                "kem_alg": result.header["kem_alg"],
                "total_decrypt_time": result.timings.get("total_decrypt_time"),
            }
            set_json(self.result, summary)
            self.set_evidence(
                result.header,
                {
                    "last_operation": "decrypt",
                    "decrypted_sha256": result.plaintext_sha256,
                    "hash_matches": result.hash_matches,
                },
            )
            self.log(f"文件解密成功：{result.output_path}")
            QMessageBox.information(self, "解密成功", "文件解密完成，SHA-256 校验一致。" if result.hash_matches else "解密完成，但 hash 不一致。")
        except Exception as exc:
            self.log(f"文件解密失败：{type(exc).__name__}: {exc}")
            QMessageBox.critical(self, "解密失败", f"认证失败 / 密文被篡改 / 密钥错误\n\n{exc}")
        finally:
            self.set_busy(False, "就绪")
