"""Application factory and configuration."""
import logging
import logging.config
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from api.v1.endpoints import assets as assets_v1
from api.v2.routes import measurements_router
from core.config import get_config
from services import measurement_legacy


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
    """Create and configure the FastAPI application."""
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

    app.include_router(assets_v1.router, prefix="/api/v1")
    app.include_router(measurements_router.router, prefix="/api/v1")
    app.include_router(measurement_legacy.router)

    return app
