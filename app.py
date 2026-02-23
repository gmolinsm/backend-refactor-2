"""Application factory and configuration."""

import logging
import logging.config
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from core.config import get_config
from core.request_context import request_id_ctx
from db.session import get_engine
from routes import assets, auth, measurements, measurements_legacy


class _RequestIdFilter(logging.Filter):
    """Inject the current request-correlation ID into every log record.

    Reads from the ``request_id_ctx`` ContextVar set by the HTTP middleware so
    all loggers — regardless of where in the call stack they live — include the
    same ID, making it easy to group all log lines from a single request in any
    log aggregator.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_ctx.get("-")
        # uvicorn adds color_message as an extra field for terminal rendering;
        # strip it so it doesn't pollute JSON output.
        record.__dict__.pop("color_message", None)
        return True


def _configure_logging(log_level: str) -> None:
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            # --- filters ---------------------------------------------------------
            "filters": {
                "request_id": {"()": _RequestIdFilter},
            },
            # --- formatters ------------------------------------------------------
            # JSON output so log aggregators (Datadog, CloudWatch, ELK, …) can
            # parse fields without brittle regex. Every record gets: timestamp,
            # level, logger name, message, and the request_id injected by the
            # filter above.
            "formatters": {
                "json": {
                    "()": "pythonjsonlogger.jsonlogger.JsonFormatter",
                    "format": "%(asctime)s %(levelname)s %(name)s %(message)s %(request_id)s",
                },
            },
            # --- handlers --------------------------------------------------------
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "json",
                    "filters": ["request_id"],
                },
            },
            # --- root logger -----------------------------------------------------
            "root": {
                "handlers": ["console"],
                "level": log_level.upper(),
            },
            # --- uvicorn loggers -------------------------------------------------
            # Route uvicorn's own loggers through our handler so the entire
            # process speaks one consistent JSON format. propagate=False prevents
            # double-emission to the root logger.
            "loggers": {
                "uvicorn": {
                    "handlers": ["console"],
                    "level": log_level.upper(),
                    "propagate": False,
                },
                "uvicorn.error": {
                    "handlers": ["console"],
                    "level": log_level.upper(),
                    "propagate": False,
                },
                "uvicorn.access": {
                    "handlers": ["console"],
                    "level": log_level.upper(),
                    "propagate": False,
                },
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

    # -------------------------------------------------------------------------
    # Request / response logging middleware (point 2 + 4 — timing & correlation)
    # -------------------------------------------------------------------------
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        """Assign a correlation ID to every request and log method/path/status/latency."""
        request_id = str(uuid.uuid4())
        request_id_ctx.set(request_id)

        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 1)

        logger.info(
            "http_request",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )

        # Surface the correlation ID to callers so they can include it in
        # bug reports / support tickets.
        response.headers["X-Request-ID"] = request_id
        return response

    # -------------------------------------------------------------------------
    # Global exception handler
    # -------------------------------------------------------------------------
    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):  # noqa: F841
        logger.exception("Unhandled exception on %s %s: %s", request.method, request.url, exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    # -------------------------------------------------------------------------
    # Health check
    # -------------------------------------------------------------------------
    @app.get("/health", tags=["health"])
    async def get_health():
        """Readiness probe — verifies DB and Redis connectivity."""
        checks: dict[str, str] = {}

        try:
            with get_engine().connect() as conn:
                conn.execute(text("SELECT 1"))
            checks["database"] = "ok"
        except Exception:
            logger.warning("Database health check failed", exc_info=True)
            checks["database"] = "error"

        from auth.redis_client import ping as redis_ping

        redis_ok = redis_ping()
        if not redis_ok:
            logger.warning("Redis health check failed")
        checks["redis"] = "ok" if redis_ok else "error"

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
