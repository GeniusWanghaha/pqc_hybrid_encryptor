from __future__ import annotations

from pathlib import Path


def require_existing_file(path: str | Path, label: str = "file") -> Path:
    target = Path(path)
    if not target.is_file():
        raise FileNotFoundError(f"{label} does not exist: {target}")
    return target


def ensure_parent(path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    return target
