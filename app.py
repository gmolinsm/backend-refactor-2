"""Application factory and configuration."""

import logging
import logging.config

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from core.config import get_config
from db.session import get_engine
from routes import assets, auth, measurements, measurements_legacy


def _configure_logging(log_level: str) -> None:
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": "%(asctime)s %(levelname)s %(name)s: %(message)s",
                    "datefmt": "%Y-%m-%dT%H:%M:%S",
                }
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "default",
                }
            },
            "root": {
                "handlers": ["console"],
                "level": log_level.upper(),
            },
        }
    )


def create_app() -> FastAPI:
    """Create and configure the FastAPI application.

    Database initialisation and seeding are the caller's responsibility and
    must be performed before this function is called — see main.py for the
    production boot sequence and tests/conftest.py for the test equivalent.
    """
    settings = get_config()
    _configure_logging(settings.log_level)

    logger = logging.getLogger(__name__)
    logger.info("Starting %s (debug=%s)", settings.app_name, settings.debug_mode)

    app = FastAPI(
        title=settings.app_name,
        version=settings.api_version,
        debug=settings.debug_mode,
    )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):  # noqa: F841
        logger.exception("Unhandled exception on %s %s: %s", request.method, request.url, exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    @app.get("/health", tags=["health"])
    async def get_health():
        """Readiness probe — verifies DB and Redis connectivity."""
        checks: dict[str, str] = {}

        try:
            with get_engine().connect() as conn:
                conn.execute(text("SELECT 1"))
            checks["database"] = "ok"
        except Exception:
            checks["database"] = "error"

        from auth.redis_client import ping as redis_ping

        checks["redis"] = "ok" if redis_ping() else "error"

        healthy = all(v == "ok" for v in checks.values())
        return JSONResponse(
            status_code=200 if healthy else 503,
            content={
                "status": "ok" if healthy else "degraded",
                "version": settings.api_version,
                "checks": checks,
            },
        )

    app.include_router(auth.router, prefix="/auth", tags=["auth"])
    app.include_router(assets.router, prefix="/api/v1", tags=["assets"])
    app.include_router(measurements.router, prefix="/api/v1", tags=["measurements"])
    app.include_router(measurements_legacy.router, tags=["measurements legacy"])

    return app
