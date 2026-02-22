"""Main entry point for the application."""
import uvicorn

from app import create_app
from core.config import get_config

from fastapi.middleware.cors import CORSMiddleware

app = create_app()

_origins = [o.strip() for o in get_config().allowed_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)

if __name__ == "__main__":
    settings = get_config()
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug_mode,
    )
