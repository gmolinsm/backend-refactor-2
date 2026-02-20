"""Application factory and configuration."""
import logging
import logging.config

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from core.config import get_config
from routes import assets, measurements, measurements_legacy
from routes.auth import router as auth_router


def _configure_logging(log_level: str) -> None:
    logging.config.dictConfig({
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
    })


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
        """Liveness probe — returns 200 with status ok."""
        return JSONResponse(content={"status": "ok"})

    app.include_router(auth_router)
    app.include_router(assets.router, prefix="/api/v1")
    app.include_router(measurements.router, prefix="/api/v1")
    app.include_router(measurements_legacy.router)

    return app
