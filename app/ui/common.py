from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


def page_header(title: str, description: str) -> tuple[QWidget, QLabel]:
    wrapper = QWidget()
    layout = QVBoxLayout(wrapper)
    layout.setContentsMargins(0, 0, 0, 6)
    title_label = QLabel(title)
    title_label.setObjectName("PageTitle")
    desc_label = QLabel(description)
    desc_label.setObjectName("Muted")
    desc_label.setWordWrap(True)
    layout.addWidget(title_label)
    layout.addWidget(desc_label)
    return wrapper, title_label


def readonly_text(min_height: int = 160) -> QTextEdit:
    box = QTextEdit()
    box.setReadOnly(True)
    box.setMinimumHeight(min_height)
    return box


def set_json(text_box: QTextEdit, value: object) -> None:
    text_box.setPlainText(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))


def file_picker(
    line_edit: QLineEdit,
    title: str,
    save: bool = False,
    filter_text: str = "All files (*.*)",
) -> QPushButton:
    button = QPushButton("浏览")

    def choose() -> None:
        if save:
            path, _ = QFileDialog.getSaveFileName(line_edit, title, line_edit.text(), filter_text)
        else:
            path, _ = QFileDialog.getOpenFileName(line_edit, title, line_edit.text(), filter_text)
        if path:
            line_edit.setText(path)

    button.clicked.connect(choose)
    return button


def path_row(label_text: str, line_edit: QLineEdit, browse_button: QPushButton) -> QHBoxLayout:
    layout = QHBoxLayout()
    label = QLabel(label_text)
    label.setFixedWidth(110)
    layout.addWidget(label)
    layout.addWidget(line_edit, 1)
    layout.addWidget(browse_button)
    return layout


def append_result(text_box: QTextEdit, message: str) -> None:
    text_box.append(message)
    text_box.ensureCursorVisible()
