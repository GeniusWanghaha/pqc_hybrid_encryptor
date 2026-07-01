from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.crypto.file_format import read_envelope


def envelope_summary(path: str | Path) -> dict[str, Any]:
    header, ciphertext = read_envelope(path)
    return {
        "header": header,
        "ciphertext_size": len(ciphertext),
        "nonce_length": len(header.get("nonce_b64", "")),
        "salt_length": len(header.get("salt_b64", "")),
        "mlkem_ciphertext_b64_length": len(header.get("mlkem_ciphertext_b64", "")),
        "x25519_ephemeral_public_b64_length": len(header.get("x25519_ephemeral_public_b64", "")),
    }


def export_json(path: str | Path, data: dict[str, Any]) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    return target
