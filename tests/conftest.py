"""Pytest configuration and shared fixtures.

The test suite uses an in-memory SQLite database so it can run without a
live PostgreSQL or Redis instance.

Two clients are provided:
- ``client``         — auth dependency overridden; use for business-logic tests.
- ``client_no_auth`` — auth runs for real (against FakeRedis + SQLite); use to
                       test login, logout, and 401 enforcement.
"""

from contextlib import contextmanager
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app import create_app
from auth.dependencies import get_current_user
from auth.password import hash_password
from db.base import Base
from db.models import User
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
# Shared setup helper
# ---------------------------------------------------------------------------


@contextmanager
def _build_client(*, override_auth: bool):
    """Spin up an in-memory app and yield a TestClient.

    Parameters
    ----------
    override_auth:
        When True the ``get_current_user`` dependency is replaced with a
        stub that always returns an active user (no token required).
        When False the real JWT + Redis path executes, allowing auth
        behaviour to be tested end-to-end against FakeRedis.
    """
    fake_redis = _FakeRedis()

    with patch("auth.redis_client._get_client", return_value=fake_redis):
        # 1. Initialise the in-memory database
        engine, session_factory = setup_engine("sqlite://")
        Base.metadata.create_all(bind=engine)

        # 2. Seed tables with test data (includes an inactive user for auth tests)
        db = session_factory()
        try:
            seed_database(db)
            db.add(
                User(
                    username="inactive_user",
                    hashed_password=hash_password("password"),
                    is_active=False,
                )
            )
            db.commit()
        finally:
            db.close()

        # 3. Create app and wire overrides
        def _override_get_db():
            db = session_factory()
            try:
                yield db
            finally:
                db.close()

        def _override_get_current_user():
            return User(id=1, username="testuser", hashed_password="", is_active=True)

        app = create_app()
        app.dependency_overrides[get_db] = _override_get_db
        if override_auth:
            app.dependency_overrides[get_current_user] = _override_get_current_user

        with TestClient(app) as c:
            yield c


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def client():
    """TestClient with auth bypassed — for business-logic tests."""
    with _build_client(override_auth=True) as c:
        yield c


@pytest.fixture(scope="module")
def client_no_auth():
    """TestClient with real auth — for login/logout/401 tests."""
    with _build_client(override_auth=False) as c:
        yield c
