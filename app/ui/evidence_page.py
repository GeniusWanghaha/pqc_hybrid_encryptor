from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import QGroupBox, QVBoxLayout, QWidget

from app.crypto.file_format import b64d
from app.ui.common import page_header, readonly_text, set_json


class EvidencePage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.header: dict[str, Any] | None = None
        self.context: dict[str, Any] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        header, _ = page_header("密码证据", "展示最近一次操作的 envelope 摘要、算法标识、字段长度和 hash 对比结果。")
        root.addWidget(header)
        box = QGroupBox("最近一次操作")
        layout = QVBoxLayout(box)
        self.result = readonly_text(420)
        layout.addWidget(self.result)
        root.addWidget(box, 1)
        self.refresh()

    def update_evidence(self, header: dict[str, Any], context: dict[str, Any]) -> None:
        self.header = header
        self.context = context
        self.refresh()

    def refresh(self) -> None:
        if not self.header:
            self.result.setPlainText("暂无 envelope。请先执行一次加密或解密。")
            return
        summary = {
            "version": self.header.get("version"),
            "mode": self.header.get("mode"),
            "kem_alg": self.header.get("kem_alg"),
            "aead": self.header.get("aead"),
            "kdf": self.header.get("kdf"),
            "nonce_length_bytes": len(b64d(self.header["nonce_b64"], "nonce_b64")),
            "salt_length_bytes": len(b64d(self.header["salt_b64"], "salt_b64")),
            "mlkem_ciphertext_length_bytes": len(b64d(self.header["mlkem_ciphertext_b64"], "mlkem_ciphertext_b64")) if "mlkem_ciphertext_b64" in self.header else 0,
            "x25519_ephemeral_public_length_bytes": len(b64d(self.header["x25519_ephemeral_public_b64"], "x25519_ephemeral_public_b64")) if "x25519_ephemeral_public_b64" in self.header else 0,
            "plaintext_sha256": self.header.get("plaintext_sha256"),
            "context": self.context,
            "envelope_header": self.header,
        }
        set_json(self.result, summary)
