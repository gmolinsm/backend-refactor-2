"""Main entry point for the application."""
import uvicorn
from app import create_app
from core.config import get_config

app = create_app()

if __name__ == "__main__":
    settings = get_config()
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug_mode,  # hot-reload only in dev (DEBUG_MODE=true)
    )
