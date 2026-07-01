class CryptoError(Exception):
    """Base exception for cryptographic workflow failures."""


class KeyFormatError(CryptoError):
    """Raised when a public or private key package is malformed."""


class PrivateKeyPasswordError(CryptoError):
    """Raised when a private key password is wrong or the key cannot be opened."""


class EnvelopeFormatError(CryptoError):
    """Raised when an encrypted file envelope is malformed."""


class AuthenticationFailedError(CryptoError):
    """Raised when AES-GCM authentication fails."""


class UnsupportedAlgorithmError(CryptoError):
    """Raised when a requested algorithm or mode is unsupported."""


class DependencyMissingError(CryptoError):
    """Raised when a required crypto dependency is unavailable."""
