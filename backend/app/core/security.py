"""Symmetric encryption helpers for secrets stored at rest (broker passwords)."""
from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


def _fernet() -> Fernet:
    key = settings.secret_encryption_key.encode()
    try:
        return Fernet(key)
    except (ValueError, TypeError) as exc:  # malformed / placeholder key
        raise RuntimeError(
            "SECRET_ENCRYPTION_KEY is not a valid Fernet key. Generate one with: "
            'python -c "from cryptography.fernet import Fernet; '
            'print(Fernet.generate_key().decode())"'
        ) from exc


def encrypt_secret(plaintext: str) -> str:
    """Encrypt a secret for storage. Returns a URL-safe token string."""
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt_secret(token: str) -> str:
    """Decrypt a previously encrypted secret."""
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken as exc:
        raise RuntimeError("Failed to decrypt secret (wrong key or corrupt data).") from exc
