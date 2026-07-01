from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from app import VERSION
from app.crypto.errors import KeyFormatError, PrivateKeyPasswordError
from app.crypto.file_format import b64d, b64e, canonical_json_bytes, now_iso
from app.crypto.hashes import sha256_bytes
from app.crypto.mlkem_provider import get_provider, normalize_kem_alg
from app.crypto.x25519_kem import generate_keypair as generate_x25519_keypair

PUBLIC_KEY_TYPE = "pqc_hybrid_public_key"
PRIVATE_KEY_TYPE = "pqc_hybrid_private_key"
PRIVATE_PAYLOAD_TYPE = "pqc_hybrid_private_key_payload"
SCRYPT_PARAMS = {"n": 2**14, "r": 8, "p": 1, "length": 32}
PRIVATE_SALT_SIZE = 16
PRIVATE_NONCE_SIZE = 12


@dataclass(frozen=True)
class KeyGenerationResult:
    public_key: dict[str, Any]
    private_payload: dict[str, Any]
    encrypted_private_key: dict[str, Any]
    public_path: Path | None = None
    private_path: Path | None = None


def fingerprint_public(public_key_without_fingerprint: dict[str, Any]) -> str:
    return sha256_bytes(canonical_json_bytes(public_key_without_fingerprint))


def derive_private_wrap_key(password: str, salt: bytes, params: dict[str, int] | None = None) -> bytes:
    if not password:
        raise PrivateKeyPasswordError("Private key password cannot be empty.")
    p = params or SCRYPT_PARAMS
    kdf = Scrypt(salt=salt, length=p.get("length", 32), n=p.get("n", 2**14), r=p.get("r", 8), p=p.get("p", 1))
    return kdf.derive(password.encode("utf-8"))


def generate_key_material(kem_alg: str) -> tuple[dict[str, Any], dict[str, Any]]:
    alg = normalize_kem_alg(kem_alg)
    x_keypair = generate_x25519_keypair()
    ml_keypair = get_provider().generate_keypair(alg)
    public_base = {
        "type": PUBLIC_KEY_TYPE,
        "version": VERSION,
        "kem_alg": alg,
        "x25519_public_b64": b64e(x_keypair.public_key),
        "mlkem_public_b64": b64e(ml_keypair.public_key),
    }
    fingerprint = fingerprint_public(public_base)
    public_key = dict(public_base, fingerprint=fingerprint)
    private_payload = {
        "type": PRIVATE_PAYLOAD_TYPE,
        "version": VERSION,
        "kem_alg": alg,
        "x25519_private_b64": b64e(x_keypair.private_key),
        "x25519_public_b64": b64e(x_keypair.public_key),
        "mlkem_private_b64": b64e(ml_keypair.private_key),
        "mlkem_public_b64": b64e(ml_keypair.public_key),
        "public_fingerprint": fingerprint,
        "created_at": now_iso(),
    }
    return public_key, private_payload


def encrypt_private_payload(private_payload: dict[str, Any], password: str) -> dict[str, Any]:
    salt = os.urandom(PRIVATE_SALT_SIZE)
    nonce = os.urandom(PRIVATE_NONCE_SIZE)
    key = derive_private_wrap_key(password, salt)
    aad = str(private_payload["public_fingerprint"]).encode("ascii")
    ciphertext = AESGCM(key).encrypt(nonce, canonical_json_bytes(private_payload), aad)
    return {
        "type": PRIVATE_KEY_TYPE,
        "version": VERSION,
        "kdf": "scrypt",
        "kdf_params": dict(SCRYPT_PARAMS),
        "salt_b64": b64e(salt),
        "nonce_b64": b64e(nonce),
        "ciphertext_b64": b64e(ciphertext),
        "public_fingerprint": private_payload["public_fingerprint"],
    }


def decrypt_private_payload(encrypted_private_key: dict[str, Any], password: str) -> dict[str, Any]:
    validate_private_key_package(encrypted_private_key)
    try:
        salt = b64d(encrypted_private_key["salt_b64"], "private salt")
        nonce = b64d(encrypted_private_key["nonce_b64"], "private nonce")
        ciphertext = b64d(encrypted_private_key["ciphertext_b64"], "private ciphertext")
        key = derive_private_wrap_key(password, salt, encrypted_private_key.get("kdf_params", SCRYPT_PARAMS))
        aad = str(encrypted_private_key["public_fingerprint"]).encode("ascii")
        plaintext = AESGCM(key).decrypt(nonce, ciphertext, aad)
        payload = json.loads(plaintext.decode("utf-8"))
    except InvalidTag as exc:
        raise PrivateKeyPasswordError("私钥口令错误，或私钥文件已损坏。") from exc
    except PrivateKeyPasswordError:
        raise
    except Exception as exc:
        raise KeyFormatError("Unable to decrypt private key package.") from exc
    validate_private_payload(payload)
    if payload["public_fingerprint"] != encrypted_private_key["public_fingerprint"]:
        raise KeyFormatError("Private key fingerprint does not match wrapper metadata.")
    return payload


def validate_public_key(public_key: dict[str, Any]) -> None:
    fields = ["type", "version", "kem_alg", "x25519_public_b64", "mlkem_public_b64", "fingerprint"]
    missing = [field for field in fields if field not in public_key]
    if missing:
        raise KeyFormatError(f"Public key missing field(s): {', '.join(missing)}")
    if public_key["type"] != PUBLIC_KEY_TYPE:
        raise KeyFormatError("Invalid public key type.")
    if public_key["version"] != VERSION:
        raise KeyFormatError(f"Unsupported public key version: {public_key['version']}")
    normalize_kem_alg(public_key["kem_alg"])
    expected = fingerprint_public({key: public_key[key] for key in fields if key not in ("fingerprint",)})
    if expected != public_key["fingerprint"]:
        raise KeyFormatError("Public key fingerprint mismatch.")
    b64d(public_key["x25519_public_b64"], "x25519_public_b64")
    b64d(public_key["mlkem_public_b64"], "mlkem_public_b64")


def validate_private_key_package(encrypted_private_key: dict[str, Any]) -> None:
    fields = ["type", "version", "kdf", "salt_b64", "nonce_b64", "ciphertext_b64", "public_fingerprint"]
    missing = [field for field in fields if field not in encrypted_private_key]
    if missing:
        raise KeyFormatError(f"Private key package missing field(s): {', '.join(missing)}")
    if encrypted_private_key["type"] != PRIVATE_KEY_TYPE:
        raise KeyFormatError("Invalid private key package type.")
    if encrypted_private_key["version"] != VERSION:
        raise KeyFormatError(f"Unsupported private key version: {encrypted_private_key['version']}")
    if encrypted_private_key["kdf"] != "scrypt":
        raise KeyFormatError("Unsupported private key KDF.")


def validate_private_payload(payload: dict[str, Any]) -> None:
    fields = [
        "type",
        "version",
        "kem_alg",
        "x25519_private_b64",
        "x25519_public_b64",
        "mlkem_private_b64",
        "mlkem_public_b64",
        "public_fingerprint",
    ]
    missing = [field for field in fields if field not in payload]
    if missing:
        raise KeyFormatError(f"Private key payload missing field(s): {', '.join(missing)}")
    if payload["type"] != PRIVATE_PAYLOAD_TYPE:
        raise KeyFormatError("Invalid private key payload type.")
    if payload["version"] != VERSION:
        raise KeyFormatError(f"Unsupported private payload version: {payload['version']}")
    normalize_kem_alg(payload["kem_alg"])


def generate_key_bundle(kem_alg: str, password: str) -> KeyGenerationResult:
    public_key, private_payload = generate_key_material(kem_alg)
    encrypted_private_key = encrypt_private_payload(private_payload, password)
    return KeyGenerationResult(public_key, private_payload, encrypted_private_key)


def save_json(path: str | Path, data: dict[str, Any]) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    return target


def load_json(path: str | Path) -> dict[str, Any]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception as exc:
        raise KeyFormatError(f"Cannot read JSON file: {path}") from exc
    if not isinstance(data, dict):
        raise KeyFormatError("Key package JSON must be an object.")
    return data


def export_key_bundle(out_prefix: str | Path, password: str, kem_alg: str) -> KeyGenerationResult:
    result = generate_key_bundle(kem_alg, password)
    prefix = Path(out_prefix)
    public_path = prefix.with_name(prefix.name + "_public.json")
    private_path = prefix.with_name(prefix.name + "_private.json")
    save_json(public_path, result.public_key)
    save_json(private_path, result.encrypted_private_key)
    return KeyGenerationResult(result.public_key, result.private_payload, result.encrypted_private_key, public_path, private_path)


def load_public_key(path: str | Path) -> dict[str, Any]:
    public_key = load_json(path)
    validate_public_key(public_key)
    return public_key


def load_private_key(path: str | Path, password: str) -> dict[str, Any]:
    encrypted = load_json(path)
    return decrypt_private_payload(encrypted, password)
