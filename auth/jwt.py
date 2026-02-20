"""JWT access-token creation and decoding."""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from jose import JWTError, jwt


def create_access_token(subject: str) -> Tuple[str, str]:
    """Create a signed JWT for *subject* (username).

    Returns ``(encoded_token, jti)`` so the caller can store the JTI in Redis.
    """
    from core.config import get_config  # local import avoids circular deps at module load
    settings = get_config()

    jti = str(uuid.uuid4())
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": subject,
        "jti": jti,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    token = jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)
    return token, jti


def decode_token(token: str) -> Optional[dict]:
    """Verify signature + expiry and return the payload, or ``None`` on failure."""
    from core.config import get_config
    settings = get_config()

    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except JWTError:
        return None
