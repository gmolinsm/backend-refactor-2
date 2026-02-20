"""Database engine and session management."""
from typing import Generator, Optional, Tuple

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

# Module-level singletons — initialised by setup_engine() which is called
# from create_app() (production) or from tests/conftest.py (test suite).
_engine: Optional[Engine] = None
_SessionFactory: Optional[sessionmaker] = None


def setup_engine(
    database_url: Optional[str] = None,
    **engine_kwargs,
) -> Tuple[Engine, sessionmaker]:
    """Create (or replace) the engine and session factory.

    Call this once at startup.  Tests can call it again with a SQLite URL
    before building the app so that all subsequent get_db() calls use the
    test database.
    """
    global _engine, _SessionFactory

    if database_url is None:
        from core.config import get_config
        database_url = get_config().database_url

    is_sqlite = database_url.startswith("sqlite")
    if is_sqlite:
        # For in-memory SQLite (no file path after "sqlite://") every new
        # connection would otherwise get a fresh, empty database.  StaticPool
        # forces all sessions to share a single underlying connection so that
        # tables created during seeding remain visible to request handlers.
        is_memory = database_url in ("sqlite://", "sqlite:///:memory:")
        if is_memory:
            from sqlalchemy.pool import StaticPool
            engine_kwargs.setdefault("connect_args", {"check_same_thread": False})
            engine_kwargs.setdefault("poolclass", StaticPool)
        else:
            engine_kwargs.setdefault("connect_args", {"check_same_thread": False})
        _engine = create_engine(database_url, **engine_kwargs)
    else:
        _engine = create_engine(database_url, pool_pre_ping=True, **engine_kwargs)
    _SessionFactory = sessionmaker(autocommit=False, autoflush=False, bind=_engine)
    return _engine, _SessionFactory


def get_engine() -> Engine:
    if _engine is None:
        setup_engine()
    return _engine  # type: ignore[return-value]


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency — yields a database session per request."""
    if _SessionFactory is None:
        setup_engine()
    db: Session = _SessionFactory()  # type: ignore[misc]
    try:
        yield db
    finally:
        db.close()
