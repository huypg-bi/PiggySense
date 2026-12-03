from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

SERVER_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """All configuration comes from the environment or server/.env. No secrets in code."""

    model_config = SettingsConfigDict(
        env_file=SERVER_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    postgres_user: str
    postgres_password: SecretStr
    postgres_db: str
    # Not "localhost": on Windows that tries ::1 first and stalls, as Docker binds IPv4 only.
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5433

    jwt_secret: SecretStr = Field(min_length=32)
    jwt_expire_minutes: int = 1440

    cors_origins: str = ""
    app_timezone: str = "Asia/Ho_Chi_Minh"

    gemini_api_key: SecretStr | None = None
    # Tried in order; the next one is used when a model is overloaded or retired.
    gemini_models: str = "gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3.5-flash"

    demo_user_email: str | None = None
    demo_user_password: SecretStr | None = None

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )

    @property
    def gemini_model_list(self) -> list[str]:
        return [name.strip() for name in self.gemini_models.split(",") if name.strip()]

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
