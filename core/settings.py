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
    # Logging level: DEBUG, INFO, WARNING, ERROR
    log_level: str = "INFO"

    # PostgreSQL connection string
    database_url: str = "postgresql://assetapi:assetapi@localhost:5432/assetapi"

    # JWT settings
    secret_key: str = "change-me-in-production-use-a-long-random-string"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # CORS allowed origins, change in production to restrict to your frontend domains
    allowed_origins: str = ""  # Use comma-separated list in .env, e.g. "https://app.company.com,https://admin.company.com"

    # Redis connection string
    redis_url: str = "redis://localhost:6379/0"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}
