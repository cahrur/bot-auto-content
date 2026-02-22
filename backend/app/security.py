"""
BotFB — Security Utilities.

JWT token management, Argon2id password hashing, AES-GCM encryption for Facebook tokens.
"""

import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import get_settings

settings = get_settings()

# ---- Password Hashing (Argon2id) ----
pwd_context = CryptContext(
    schemes=["argon2"],
    deprecated="auto",
    argon2__rounds=3,
    argon2__memory_cost=65536,
    argon2__parallelism=4,
)


def hash_password(password: str) -> str:
    """Hash a password with Argon2id."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its Argon2id hash."""
    return pwd_context.verify(plain_password, hashed_password)


# ---- JWT Token Management ----
def create_access_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta
        or timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access",
        "jti": secrets.token_hex(16),
    })
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a JWT refresh token with longer expiry."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta
        or timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
    )
    to_encode.update({
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "refresh",
        "jti": secrets.token_hex(16),
    })
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    """
    Decode and validate a JWT token.

    Raises JWTError on invalid/expired tokens.
    """
    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )


# ---- AES-GCM Encryption (for Facebook tokens) ----
def _get_aes_key() -> bytes:
    """Derive a 32-byte AES key from the configured encryption key."""
    key_bytes = settings.ENCRYPTION_KEY.encode("utf-8")
    return hashlib.sha256(key_bytes).digest()


def encrypt_token(plaintext: str) -> str:
    """
    Encrypt a Facebook token using AES-256-GCM.

    Returns: hex-encoded string: nonce (24 hex) + ciphertext (variable).
    """
    key = _get_aes_key()
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)  # 96-bit nonce
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    return (nonce + ciphertext).hex()


def decrypt_token(encrypted_hex: str) -> str:
    """
    Decrypt a Facebook token encrypted with AES-256-GCM.

    Expects hex-encoded string with 12-byte nonce prefix.
    """
    key = _get_aes_key()
    aesgcm = AESGCM(key)
    raw = bytes.fromhex(encrypted_hex)
    nonce = raw[:12]
    ciphertext = raw[12:]
    plaintext = aesgcm.decrypt(nonce, ciphertext, None)
    return plaintext.decode("utf-8")


def redact_token(token: str, visible_chars: int = 6) -> str:
    """Redact a token for safe logging, showing only first N chars."""
    if not token or len(token) <= visible_chars:
        return "***"
    return token[:visible_chars] + "***"


def generate_dedup_hash(content: str) -> str:
    """Generate SHA-256 hash of normalized content for dedup checking."""
    normalized = " ".join(content.lower().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def generate_idempotency_key(page_id: str, draft_id: int, publish_at: str) -> str:
    """Generate an idempotency key for publish jobs."""
    raw = f"{page_id}:{draft_id}:{publish_at}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
