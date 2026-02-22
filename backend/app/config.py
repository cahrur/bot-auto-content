"""
BotFB — Application Configuration.

All settings loaded from environment variables via Pydantic BaseSettings.
"""

from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable binding."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---- App ----
    APP_NAME: str = "BotFB"
    APP_ENV: str = "development"
    APP_DEBUG: bool = False

    # ---- Database (MySQL) ----
    MYSQL_HOST: str = "db"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "botfb"
    MYSQL_PASSWORD: str = "botfbpass123"
    MYSQL_DATABASE: str = "botfb"

    # ---- Redis ----
    REDIS_URL: str = "redis://redis:6379/0"

    # ---- JWT ----
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ---- Encryption (AES-GCM for Facebook tokens) ----
    ENCRYPTION_KEY: str = "change-me-generate-fernet-key"

    # ---- Facebook / Meta Graph API ----
    FB_APP_ID: str = ""
    FB_APP_SECRET: str = ""
    FB_REDIRECT_URI: str = "http://localhost:8000/api/v1/facebook/callback"
    FB_GRAPH_API_VERSION: str = "v21.0"

    # ---- AI / OpenAI-compatible ----
    AI_BASE_URL: str = "https://api.openai.com/v1"
    AI_API_KEY: str = ""
    AI_MODEL: str = "gpt-4o-mini"
    AI_MAX_TOKENS: int = 2000
    AI_TEMPERATURE: float = 0.7

    # ---- CORS ----
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    # ---- Rate Limiting ----
    RATE_LIMIT_PER_MINUTE: int = 60

    # ---- Posting Guardrails ----
    MAX_POSTS_PER_PAGE_PER_DAY: int = 3
    MIN_POST_INTERVAL_MINUTES: int = 240

    @property
    def DATABASE_URL(self) -> str:
        """Async MySQL connection string for SQLAlchemy."""
        return (
            f"mysql+aiomysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
            f"?charset=utf8mb4"
        )

    @property
    def DATABASE_URL_SYNC(self) -> str:
        """Sync MySQL connection string for Alembic migrations."""
        return (
            f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
            f"?charset=utf8mb4"
        )

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a list."""
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def fb_graph_base_url(self) -> str:
        """Meta Graph API base URL."""
        return f"https://graph.facebook.com/{self.FB_GRAPH_API_VERSION}"

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance — created once per process."""
    return Settings()
