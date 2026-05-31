"""JWT, password hashing, config encryption, input sanitization."""

import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from cryptography.fernet import Fernet
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Patterns that may indicate prompt injection attempts (heuristic)
_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions", re.I),
    re.compile(r"disregard\s+(your\s+)?(system|safety)", re.I),
    re.compile(r"<\s*/?\s*system\s*>", re.I),
]


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(subject: str, extra: Optional[dict[str, Any]] = None) -> str:
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": subject, "exp": expire, **(extra or {})}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> Optional[dict[str, Any]]:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError:
        return None


def get_fernet() -> Optional[Fernet]:
    key = get_settings().fernet_key
    if not key:
        return None
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt_value(value: str) -> str:
    f = get_fernet()
    if not f:
        return value
    return f.encrypt(value.encode()).decode()


def decrypt_value(value: str) -> str:
    f = get_fernet()
    if not f:
        return value
    return f.decrypt(value.encode()).decode()


def generate_fernet_key() -> str:
    return Fernet.generate_key().decode()


def scan_prompt_injection(text: str) -> list[str]:
    """Return list of warning labels if heuristics match."""
    warnings: list[str] = []
    for pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            warnings.append(f"matched:{pattern.pattern[:40]}")
    return warnings


def sanitize_cli_argument(value: str) -> str:
    """Strip control chars; never pass through shell."""
    return "".join(c for c in value if c.isprintable() or c in "\n\t")


def generate_session_id() -> str:
    return secrets.token_urlsafe(32)
