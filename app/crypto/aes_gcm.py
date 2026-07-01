from __future__ import annotations

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.crypto.errors import AuthenticationFailedError, CryptoError

AES_KEY_SIZE = 32
AES_GCM_NONCE_SIZE = 12


def encrypt(key: bytes, nonce: bytes, plaintext: bytes, aad: bytes) -> bytes:
    if len(key) != AES_KEY_SIZE:
        raise CryptoError("AES-256-GCM requires a 32-byte key.")
    if len(nonce) != AES_GCM_NONCE_SIZE:
        raise CryptoError("AES-GCM nonce must be 12 bytes.")
    return AESGCM(key).encrypt(nonce, plaintext, aad)


def decrypt(key: bytes, nonce: bytes, ciphertext: bytes, aad: bytes) -> bytes:
    if len(key) != AES_KEY_SIZE:
        raise CryptoError("AES-256-GCM requires a 32-byte key.")
    if len(nonce) != AES_GCM_NONCE_SIZE:
        raise CryptoError("AES-GCM nonce must be 12 bytes.")
    try:
        return AESGCM(key).decrypt(nonce, ciphertext, aad)
    except InvalidTag as exc:
        raise AuthenticationFailedError("认证失败 / 密文被篡改 / 密钥错误") from exc
