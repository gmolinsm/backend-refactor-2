"""Attaches shared utility routes (e.g. health check) to a router."""
from fastapi import APIRouter
from fastapi.responses import JSONResponse


def cleanup(router: APIRouter) -> None:
    """Register a /health endpoint on the given router."""

    @router.get("/health", tags=["health"])
    async def get_health():
        """Liveness probe — returns 200 with status ok."""
        return JSONResponse(content={"status": "ok"})
