from __future__ import annotations

from dataclasses import dataclass

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import x25519

X25519_PUBLIC_KEY_SIZE = 32
X25519_PRIVATE_KEY_SIZE = 32


@dataclass(frozen=True)
class X25519KeyPair:
    private_key: bytes
    public_key: bytes


def _private_from_bytes(raw: bytes) -> x25519.X25519PrivateKey:
    return x25519.X25519PrivateKey.from_private_bytes(raw)


def _public_from_bytes(raw: bytes) -> x25519.X25519PublicKey:
    return x25519.X25519PublicKey.from_public_bytes(raw)


def _private_to_bytes(private_key: x25519.X25519PrivateKey) -> bytes:
    return private_key.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    )


def _public_to_bytes(public_key: x25519.X25519PublicKey) -> bytes:
    return public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )


def generate_keypair() -> X25519KeyPair:
    private = x25519.X25519PrivateKey.generate()
    return X25519KeyPair(
        private_key=_private_to_bytes(private),
        public_key=_public_to_bytes(private.public_key()),
    )


def public_from_private(private_key: bytes) -> bytes:
    return _public_to_bytes(_private_from_bytes(private_key).public_key())


def exchange(private_key: bytes, peer_public_key: bytes) -> bytes:
    return _private_from_bytes(private_key).exchange(_public_from_bytes(peer_public_key))


def encapsulate(receiver_public_key: bytes) -> tuple[bytes, bytes]:
    ephemeral = generate_keypair()
    shared_secret = exchange(ephemeral.private_key, receiver_public_key)
    return ephemeral.public_key, shared_secret


def decapsulate(receiver_private_key: bytes, ephemeral_public_key: bytes) -> bytes:
    return exchange(receiver_private_key, ephemeral_public_key)
