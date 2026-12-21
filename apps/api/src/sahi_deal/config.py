"""Application settings, read from the environment and `apps/api/.env`."""

from functools import lru_cache
from typing import Final, Literal, Self

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Lets `create_app()` run with no environment (CI's type generation, `sahi_deal.openapi`).
# Never valid when `cookie_secure` is on: a secure deployment must set its own `JWT_SECRET`.
DEV_JWT_SECRET = "dev-only-insecure-secret-change-me-0123456789"
MIN_JWT_SECRET_LENGTH = 32

# The session cookie's name. A constant, not a setting: the cookie reader in `api/deps.py` and
# the set/clear helpers in `api/auth.py` must always agree on it.
SESSION_COOKIE_NAME: Final = "sahi_session"


class Settings(BaseSettings):
    """All configuration lives here; nothing else reads environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+asyncpg://sahi:sahi@localhost:5432/sahi_deal"
    test_database_url: str = "postgresql+asyncpg://sahi:sahi@localhost:5432/sahi_deal_test"
    sql_echo: bool = False
    # Origins allowed to call the API with cookies (`CORS_ORIGINS`, a JSON list). Never "*":
    # with credentials on, Starlette's CORSMiddleware answers a wildcard by echoing back any
    # request Origin with credentials allowed, so every website could make credentialed calls.
    # The validator below rejects "*" and normalises each origin for exact matching.
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # Subcategories with fewer current offers than this are left out of `GET /categories/tree`.
    min_subcategory_offers: int = Field(default=10, ge=0)

    # Session: a signed JWT in an httpOnly, SameSite=Lax cookie.
    jwt_secret: SecretStr = SecretStr(DEV_JWT_SECRET)
    jwt_algorithm: Literal["HS256"] = "HS256"
    session_ttl_days: int = Field(default=7, ge=1)
    # True in production (HTTPS): the cookie is then only sent over TLS.
    cookie_secure: bool = False
    # Google sign-in (OAuth client from Google Cloud). Sign-in answers 503 until both are set.
    google_client_id: str | None = None
    google_client_secret: SecretStr | None = None
    google_redirect_uri: str = "http://localhost:8000/auth/google/callback"
    # Where sign-in sends the browser back to (the web app's origin).
    web_url: str = "http://localhost:3000"
    # Adds POST /auth/test-login for the e2e suite. Never on outside tests.
    enable_test_login: bool = False

    @field_validator("jwt_secret", mode="after")
    @classmethod
    def _validate_jwt_secret(cls, value: SecretStr) -> SecretStr:
        """Require a secret long enough for HS256."""
        if len(value.get_secret_value()) < MIN_JWT_SECRET_LENGTH:
            raise ValueError(
                f"JWT_SECRET must be at least {MIN_JWT_SECRET_LENGTH} characters long."
            )
        return value

    @model_validator(mode="after")
    def _reject_dev_secret_when_secure(self) -> Self:
        """A secure (production) deployment must not run with the published dev secret."""
        if self.cookie_secure and self.jwt_secret.get_secret_value() == DEV_JWT_SECRET:
            raise ValueError(
                "JWT_SECRET is the built-in development secret while COOKIE_SECURE is on. "
                "Set JWT_SECRET to a long random value."
            )
        return self

    @field_validator("cors_origins", mode="after")
    @classmethod
    def _validate_cors_origins(cls, value: list[str]) -> list[str]:
        """Reject "*" and strip whitespace and trailing slashes (Starlette matches exactly)."""
        origins: list[str] = []
        for raw in value:
            origin = raw.strip()
            if origin == "*":
                raise ValueError(
                    'CORS_ORIGINS must not contain "*": credentials are allowed, so a '
                    "wildcard would let any website make credentialed requests. "
                    "List explicit origins instead."
                )
            origins.append(origin.rstrip("/"))
        return origins


@lru_cache
def get_settings() -> Settings:
    """Return the settings, loaded once per process."""
    return Settings()
