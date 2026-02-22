"""Redis client for JWT token lifecycle management.

Each active token's JTI is stored as a key with a TTL equal to the token's
remaining lifetime.  Logout deletes the key, making the token immediately
invalid even before its JWT expiry time.
"""

from functools import lru_cache

import redis


@lru_cache(maxsize=1)
def _get_client() -> redis.Redis:
    from core.config import get_config

    return redis.from_url(get_config().redis_url, decode_responses=True)


def _key(jti: str) -> str:
    return f"token:{jti}"


def store_token(jti: str, username: str, ttl_seconds: int) -> None:
    """Persist a token JTI so it can be validated on each request."""
    _get_client().setex(_key(jti), ttl_seconds, username)


def revoke_token(jti: str) -> None:
    """Immediately invalidate a token (logout / forced revocation)."""
    _get_client().delete(_key(jti))


def is_token_valid(jti: str) -> bool:
    """Return True only if the JTI exists (not revoked, not expired)."""
    return _get_client().exists(_key(jti)) == 1


def ping() -> bool:
    """Return True if Redis is reachable."""
    try:
        return _get_client().ping()
    except Exception:
        return False
