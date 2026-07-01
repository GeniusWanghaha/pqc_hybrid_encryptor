from __future__ import annotations

from PySide6.QtWidgets import QGridLayout, QGroupBox, QLabel, QVBoxLayout, QWidget

from app import APP_AUTHOR
from app.crypto.mlkem_provider import provider_status
from app.ui.common import page_header


class OverviewPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        header, _ = page_header(
            "后量子混合文件加密系统",
            f"作者：{APP_AUTHOR}。基于 ML-KEM、X25519、HKDF-SHA256 与 AES-256-GCM 的课程设计原型系统。",
        )
        root.addWidget(header)

        author_box = QGroupBox("项目信息")
        author_layout = QVBoxLayout(author_box)
        author = QLabel(f"作者：{APP_AUTHOR}")
        author.setStyleSheet("font-size: 18px; font-weight: 700; color: #102A43;")
        topic = QLabel("题目：《面向后量子安全的混合文件加密系统设计与实现：基于 ML-KEM、X25519 与 AES-GCM》")
        topic.setWordWrap(True)
        author_layout.addWidget(author)
        author_layout.addWidget(topic)
        root.addWidget(author_box)

        modes = QGroupBox("三种加密模式")
        grid = QGridLayout(modes)
        cards = [
            ("Classic", "X25519 + AES-256-GCM", "传统椭圆曲线密钥交换，便于与现代系统对照。"),
            ("PQC", "ML-KEM + AES-256-GCM", "后量子密钥封装机制，用于面对未来量子攻击的迁移实验。"),
            ("Hybrid", "X25519 + ML-KEM + AES-256-GCM", "组合传统成熟方案与后量子方案，HKDF 统一派生会话密钥。"),
        ]
        for index, (name, algs, desc) in enumerate(cards):
            card = QGroupBox(name)
            layout = QVBoxLayout(card)
            title = QLabel(algs)
            title.setStyleSheet("font-weight: 700; color: #102A43;")
            detail = QLabel(desc)
            detail.setWordWrap(True)
            layout.addWidget(title)
            layout.addWidget(detail)
            grid.addWidget(card, 0, index)
        root.addWidget(modes)

        status = provider_status()
        provider_label = status.name
        provider_detail = status.detail
        if status.educational_fallback:
            provider_label = "pqcrypto ML-KEM provider（课程实验环境）"
            provider_detail = "当前环境未检测到 liboqs 动态库，系统使用 pqcrypto 的 ML-KEM 实现完成课程实验。"
        dep = QGroupBox("依赖库检测状态")
        dep_layout = QVBoxLayout(dep)
        dep_layout.addWidget(QLabel(f"ML-KEM Provider：{provider_label}"))
        dep_layout.addWidget(QLabel(f"Provider 状态：{provider_detail}"))
        dep_layout.addWidget(QLabel("实现说明：可在安装 liboqs 动态库后切换到 liboqs-python provider。"))
        dep_layout.addWidget(QLabel("AES-GCM / HKDF / X25519：cryptography"))
        dep_layout.addWidget(QLabel("UI：PySide6；测试：pytest；图表：matplotlib；数据：pandas"))
        root.addWidget(dep)

        security = QGroupBox("安全说明")
        security_layout = QVBoxLayout(security)
        text = QLabel(
            "本系统用于课程设计与原型验证。私钥包使用口令派生密钥后 AES-GCM 加密保存；"
            "文件内容使用随机 nonce 的 AES-GCM 认证加密；envelope header 作为 AAD 绑定，"
            "解密失败会明确提示认证失败、篡改或密钥错误。"
        )
        text.setWordWrap(True)
        security_layout.addWidget(text)
        root.addWidget(security)
        root.addStretch(1)
