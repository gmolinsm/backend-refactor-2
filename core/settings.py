"""Application settings — loaded from environment / .env file."""
from pydantic_settings import BaseSettings


class AppSettings(BaseSettings):
    """All tuneable settings for the application.

    Values can be overridden via environment variables or a .env file.
    See .env.example for the full list.
    """

    app_name: str = "AssetAPI"
    api_version: str = "v1"
    # Keep False in production; set DEBUG_MODE=true in .env only for local dev
    debug_mode: bool = False
    data_path: str = "data/signal.json"
    # Logging level: DEBUG, INFO, WARNING, ERROR
    log_level: str = "INFO"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}
