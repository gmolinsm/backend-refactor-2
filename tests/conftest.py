"""Pytest configuration and shared fixtures.

The test suite uses an in-memory SQLite database so it can run without a
live PostgreSQL or Redis instance.  Authentication and Redis token checks are
bypassed by overriding the relevant FastAPI dependencies.
"""
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app import create_app
from auth.dependencies import get_current_user
from db.base import Base
from db.models import Asset, Measurement, Signal, User  # noqa: F401 — register models
from db.seed import seed_database
from db.session import get_db, setup_engine


# ---------------------------------------------------------------------------
# Minimal in-memory Redis stub (no external service required)
# ---------------------------------------------------------------------------

class _FakeRedis:
    """Implements just the redis.Redis methods used by auth/redis_client.py."""

    def __init__(self):
        self._store: dict = {}

    def setex(self, key: str, ttl: int, value: str) -> None:
        self._store[key] = value

    def delete(self, key: str) -> None:
        self._store.pop(key, None)

    def exists(self, key: str) -> int:
        return 1 if key in self._store else 0

    def ping(self) -> bool:
        return True


# ---------------------------------------------------------------------------
# Dependency overrides
# ---------------------------------------------------------------------------

def _override_get_db():
    """Yield a session bound to the in-memory SQLite engine."""
    from db.session import _SessionFactory  # populated by setup_engine() below
    db = _SessionFactory()
    try:
        yield db
    finally:
        db.close()


def _override_get_current_user():
    """Return a synthetic active user, bypassing JWT + Redis validation."""
    return User(id=1, username="testuser", hashed_password="", is_active=True)


# ---------------------------------------------------------------------------
# App / client fixture
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def client():
    """TestClient wired to an in-memory SQLite database with auth disabled."""
    fake_redis = _FakeRedis()

    with patch("auth.redis_client._get_client", return_value=fake_redis):
        # 1. Initialise the in-memory database
        engine, session_factory = setup_engine("sqlite://")
        Base.metadata.create_all(bind=engine)

        # 2. Seed tables with test data
        db = session_factory()
        try:
            seed_database(db)
        finally:
            db.close()

        # 3. Create the app (no DB knowledge required)
        app = create_app()
        app.dependency_overrides[get_db] = _override_get_db
        app.dependency_overrides[get_current_user] = _override_get_current_user
        with TestClient(app) as c:
            yield c
