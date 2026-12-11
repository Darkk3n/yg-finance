"""Application settings, read from environment variables (and the repo-root .env locally)."""

from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import Field, field_validator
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
    # Key for HMAC-hashing invite and recovery codes (DATA_MODEL §4). At least 32 random bytes,
    # e.g. `python -c "import secrets; print(secrets.token_hex(32))"`.
    auth_code_secret: str = Field(min_length=32)
    # Public URL of the frontend: invite links point here, and passkeys are bound to its host.
    app_url: str = "http://localhost:5173"
    # Take the client IP (for rate limits) from X-Forwarded-For. Only true behind a proxy that
    # sets that header itself (Vercel does); otherwise any client could fake its IP with it.
    trust_proxy_headers: bool = False

    @property
    def webauthn_origin(self) -> str:
        """The origin the browser reports when signing, e.g. "https://finanzas.example.com"."""
        parts = urlsplit(self.app_url)
        return f"{parts.scheme}://{parts.netloc}"

    @property
    def webauthn_rp_id(self) -> str:
        """WebAuthn "relying party" id: the bare host name, e.g. "localhost"."""
        return urlsplit(self.app_url).hostname or "localhost"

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
