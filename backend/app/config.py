"""Application settings, read from environment variables (and the repo-root .env locally)."""

from functools import lru_cache
from pathlib import Path
from typing import Self
from urllib.parse import urlsplit

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/config.py -> parents[2] is the repo root, where .env lives.
REPO_ROOT_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

LOCAL_HOSTS = ("localhost", "127.0.0.1")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # A missing file is ignored, so in production (Vercel) only real env vars are used.
        env_file=REPO_ROOT_ENV_FILE,
        env_file_encoding="utf-8",
        # .env also holds POSTGRES_* vars for the container; don't fail on them.
        extra="ignore",
    )

    database_url: str
    # Key for HMAC-hashing invite and recovery codes (DATA_MODEL §4). At least 32 random bytes,
    # e.g. `python -c "import secrets; print(secrets.token_hex(32))"`.
    auth_code_secret: str = Field(min_length=32)
    # Public URL of the frontend: invite links point here, and passkeys are bound to its host.
    app_url: str = "http://localhost:5173"
    # Take the client IP (for rate limits) from X-Forwarded-For. Only true behind a proxy that
    # sets that header itself (Vercel does); otherwise any client could fake its IP with it.
    trust_proxy_headers: bool = False
    # Local development only: `POST /api/dev/sessions` signs in as any user by email, without a
    # passkey, and `pnpm cli dev-user` creates users without an invite. Never set it in Vercel:
    # with an APP_URL other than localhost the app refuses to start (see below).
    dev_login: bool = False

    @property
    def webauthn_origin(self) -> str:
        """The origin the browser reports when signing, e.g. "https://finanzas.example.com"."""
        parts = urlsplit(self.app_url)
        return f"{parts.scheme}://{parts.netloc}"

    @property
    def webauthn_rp_id(self) -> str:
        """WebAuthn "relying party" id: the bare host name, e.g. "localhost"."""
        return urlsplit(self.app_url).hostname or "localhost"

    @model_validator(mode="after")
    def dev_login_only_on_localhost(self) -> Self:
        # Runs after all fields are read (like IValidatableObject across properties). Raising here
        # makes Settings() fail, and with it the app's startup: a deployed app can't have it on.
        if self.dev_login and self.webauthn_rp_id not in LOCAL_HOSTS:
            raise ValueError(f"DEV_LOGIN is only allowed when APP_URL is local, not {self.app_url}")
        return self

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
