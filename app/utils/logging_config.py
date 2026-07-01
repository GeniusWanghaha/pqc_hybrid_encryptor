from __future__ import annotations

import logging
from pathlib import Path

from app.utils.paths import results_dir

LOG_PATH = results_dir() / "app.log"


def configure_logging(level: int = logging.INFO) -> Path:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(LOG_PATH, encoding="utf-8"),
            logging.StreamHandler(),
        ],
        force=True,
    )
    return LOG_PATH


def get_log_path() -> Path:
    return LOG_PATH
