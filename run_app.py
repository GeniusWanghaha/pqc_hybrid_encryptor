from __future__ import annotations

import sys

from app.utils.logging_config import configure_logging


def main() -> int:
    configure_logging()
    from PySide6.QtWidgets import QApplication

    from app.ui.main_window import MainWindow

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
