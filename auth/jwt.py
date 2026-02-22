"""JWT access-token creation and decoding."""

import uuid
from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt

from core.config import get_config


def create_access_token(subject: str) -> tuple[str, str]:
    """Create a signed JWT for *subject* (username).

    Returns ``(encoded_token, jti)`` so the caller can store the JTI in Redis.
    """
    settings = get_config()

    jti = str(uuid.uuid4())
    expire = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": subject,
        "jti": jti,
        "exp": expire,
        "iat": datetime.now(UTC),
    }
    token = jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)
    return token, jti


def decode_token(token: str) -> dict | None:
    """Verify signature + expiry and return the payload, or ``None`` on failure."""
    settings = get_config()

    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except JWTError:
        return None
