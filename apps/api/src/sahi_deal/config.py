"""Application settings, read from the environment and `apps/api/.env`."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configuration lives here; nothing else reads environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+asyncpg://sahi:sahi@localhost:5432/sahi_deal"
    test_database_url: str = "postgresql+asyncpg://sahi:sahi@localhost:5432/sahi_deal_test"
    sql_echo: bool = False


@lru_cache
def get_settings() -> Settings:
    """Return the settings, loaded once per process."""
    return Settings()
