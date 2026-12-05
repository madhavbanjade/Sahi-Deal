"""Application settings, read from the environment and `apps/api/.env`."""

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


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
