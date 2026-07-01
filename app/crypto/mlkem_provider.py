from __future__ import annotations

import sys
import ctypes.util
import importlib
import os
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from app.crypto.errors import DependencyMissingError, UnsupportedAlgorithmError

SUPPORTED_KEMS = ("ML-KEM-512", "ML-KEM-768", "ML-KEM-1024")
PQCRYPTO_MODULES = {
    "ML-KEM-512": "pqcrypto.kem.ml_kem_512",
    "ML-KEM-768": "pqcrypto.kem.ml_kem_768",
    "ML-KEM-1024": "pqcrypto.kem.ml_kem_1024",
}


@dataclass(frozen=True)
class MLKEMKeyPair:
    public_key: bytes
    private_key: bytes


@dataclass(frozen=True)
class ProviderStatus:
    name: str
    available: bool
    detail: str
    educational_fallback: bool


class MLKEMProvider(Protocol):
    name: str
    educational_fallback: bool

    def generate_keypair(self, kem_alg: str) -> MLKEMKeyPair:
        ...

    def encapsulate(self, kem_alg: str, public_key: bytes) -> tuple[bytes, bytes]:
        ...

    def decapsulate(self, kem_alg: str, private_key: bytes, ciphertext: bytes) -> bytes:
        ...


def normalize_kem_alg(kem_alg: str) -> str:
    normalized = kem_alg.upper().replace("_", "-")
    if normalized not in SUPPORTED_KEMS:
        raise UnsupportedAlgorithmError(f"Unsupported ML-KEM parameter set: {kem_alg}")
    return normalized


class OQSProvider:
    name = "liboqs-python"
    educational_fallback = False

    def __init__(self) -> None:
        if not self._liboqs_present():
            raise DependencyMissingError("No local liboqs shared library found; skipping oqs auto-build.")
        try:
            self.oqs = importlib.import_module("oqs")
            enabled = self.oqs.get_enabled_kem_mechanisms()
        except BaseException as exc:
            sys.modules.pop("oqs", None)
            sys.modules.pop("oqs.oqs", None)
            raise DependencyMissingError(str(exc)) from exc
        missing = [alg for alg in SUPPORTED_KEMS if alg not in enabled]
        if missing:
            raise DependencyMissingError(f"liboqs missing mechanisms: {', '.join(missing)}")

    def _liboqs_present(self) -> bool:
        if ctypes.util.find_library("oqs") or ctypes.util.find_library("liboqs"):
            return True
        install = Path(os.environ.get("OQS_INSTALL_PATH", str(Path.home() / "_oqs")))
        if platform.system() == "Windows":
            candidates = [install / "bin" / "oqs.dll", install / "bin" / "liboqs.dll"]
        elif platform.system() == "Darwin":
            candidates = [install / "lib" / "liboqs.dylib", install / "lib64" / "liboqs.dylib"]
        else:
            candidates = [install / "lib" / "liboqs.so", install / "lib64" / "liboqs.so"]
        return any(path.exists() for path in candidates)

    def generate_keypair(self, kem_alg: str) -> MLKEMKeyPair:
        alg = normalize_kem_alg(kem_alg)
        with self.oqs.KeyEncapsulation(alg) as kem:
            public_key = kem.generate_keypair()
            private_key = kem.export_secret_key()
        return MLKEMKeyPair(public_key=public_key, private_key=private_key)

    def encapsulate(self, kem_alg: str, public_key: bytes) -> tuple[bytes, bytes]:
        alg = normalize_kem_alg(kem_alg)
        with self.oqs.KeyEncapsulation(alg) as kem:
            ciphertext, shared_secret = kem.encap_secret(public_key)
        return ciphertext, shared_secret

    def decapsulate(self, kem_alg: str, private_key: bytes, ciphertext: bytes) -> bytes:
        alg = normalize_kem_alg(kem_alg)
        with self.oqs.KeyEncapsulation(alg, private_key) as kem:
            return kem.decap_secret(ciphertext)


class PQCryptoProvider:
    name = "pqcrypto educational fallback provider"
    educational_fallback = True

    def _module(self, kem_alg: str):
        alg = normalize_kem_alg(kem_alg)
        module_name = PQCRYPTO_MODULES[alg]
        try:
            return importlib.import_module(module_name)
        except Exception as exc:
            raise DependencyMissingError(f"pqcrypto module unavailable: {module_name}") from exc

    def generate_keypair(self, kem_alg: str) -> MLKEMKeyPair:
        module = self._module(kem_alg)
        public_key, private_key = module.generate_keypair()
        return MLKEMKeyPair(public_key=public_key, private_key=private_key)

    def encapsulate(self, kem_alg: str, public_key: bytes) -> tuple[bytes, bytes]:
        module = self._module(kem_alg)
        ciphertext, shared_secret = module.encrypt(public_key)
        return ciphertext, shared_secret

    def decapsulate(self, kem_alg: str, private_key: bytes, ciphertext: bytes) -> bytes:
        module = self._module(kem_alg)
        return module.decrypt(private_key, ciphertext)


_provider: MLKEMProvider | None = None
_status: ProviderStatus | None = None


def get_provider() -> MLKEMProvider:
    global _provider, _status
    if _provider is not None:
        return _provider
    try:
        _provider = OQSProvider()
        _status = ProviderStatus(_provider.name, True, "liboqs-python is active.", False)
        return _provider
    except BaseException as oqs_exc:
        try:
            candidate = PQCryptoProvider()
            candidate.generate_keypair("ML-KEM-512")
            _provider = candidate
            _status = ProviderStatus(
                candidate.name,
                True,
                f"liboqs unavailable ({oqs_exc}); using pqcrypto fallback for course demonstration.",
                True,
            )
            return _provider
        except Exception as pq_exc:
            _status = ProviderStatus(
                "none",
                False,
                f"liboqs unavailable ({oqs_exc}); pqcrypto unavailable ({pq_exc}).",
                False,
            )
            raise DependencyMissingError(_status.detail) from pq_exc


def provider_status() -> ProviderStatus:
    global _status
    if _status is None:
        try:
            get_provider()
        except Exception:
            pass
    if _status is None:
        return ProviderStatus("unknown", False, "Provider has not been initialized.", False)
    return _status
