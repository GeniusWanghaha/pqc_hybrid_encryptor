from __future__ import annotations

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication

from app.ui.main_window import MainWindow


def main() -> int:
    output_dir = PROJECT_ROOT / "output" / "pdf" / "assets"
    output_dir.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance() or QApplication([])
    for font_path in [
        r"C:\Windows\Fonts\NotoSansSC-VF.ttf",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
    ]:
        if Path(font_path).exists():
            QFontDatabase.addApplicationFont(font_path)
    app.setFont(QFont("Noto Sans SC", 10))
    window = MainWindow()
    window.resize(1280, 820)
    window.show()
    app.processEvents()

    page_names = []
    for index in range(window.stack.count()):
        window.nav.setCurrentRow(index)
        app.processEvents()
        pixmap = window.grab()
        label = window.nav.item(index).text()
        filename = f"ui_{index + 1:02d}_{label}.png".replace("/", "_").replace("\\", "_")
        path = output_dir / filename
        pixmap.save(str(path))
        page_names.append((label, path))
        print(f"{label}: {path}")

    window.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
