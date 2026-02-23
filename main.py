"""Main entry point for the application."""

import uvicorn
from fastapi.middleware.cors import CORSMiddleware

from app import create_app
from core.config import get_config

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
    # Pass the app object directly (not the "main:app" import string) so
    # uvicorn uses the already-created instance without re-importing this
    # module, which would call create_app() — and its startup log — a second
    # time. Note: hot-reload requires the string form; for development use
    # the CLI instead:  uvicorn main:app --reload
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        # Disable uvicorn's default log config so our dictConfig (set up in
        # create_app → _configure_logging) is the sole logging authority.
        # The uvicorn.* loggers are explicitly registered in _configure_logging
        # so their output still flows through our JSON handler.
        log_config=None,
    )
