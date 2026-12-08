"""Application settings, read from environment variables (and the repo-root .env locally)."""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/config.py -> parents[2] is the repo root, where .env lives.
REPO_ROOT_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # A missing file is ignored, so in production (Vercel) only real env vars are used.
        env_file=REPO_ROOT_ENV_FILE,
        env_file_encoding="utf-8",
        # .env also holds POSTGRES_* vars for the container; don't fail on them.
        extra="ignore",
    )

    database_url: str

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, value: str) -> str:
        """Neon and most providers hand out `postgresql://...` URLs; SQLAlchemy needs the driver."""
        for prefix in ("postgresql://", "postgres://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value.removeprefix(prefix)
        return value


@lru_cache
def get_settings() -> Settings:
    # pydantic-settings fills the fields from the environment; the type checker can't see that.
    return Settings()  # type: ignore[call-arg]
