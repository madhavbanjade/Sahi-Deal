"""Shared fixtures.

- `migrated_db` / `db`: a migrated test database and a session rolled back after each test.
- `settings`, `app_factory`, `app`, `client`: the API wired to the `db` session and to test
  settings (a known JWT secret, `cookie_secure=False`) through dependency overrides.
- `user_factory`, `user_password`, `token_codec`: users and session tokens for auth tests.

Modules that may not exist yet (repositories, the auth router) are imported inside fixture
bodies, so the test files still collect and each test fails on its own.
"""

from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx2
import pytest
import pytest_asyncio
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from sqlalchemy import NullPool
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from sahi_deal.config import Settings, get_settings
from sahi_deal.db.models import User
from sahi_deal.db.session import get_session
from sahi_deal.main import create_app
from sahi_deal.services.security import PasswordHasher, TokenCodec

TEST_JWT_SECRET = "test-only-jwt-secret-for-the-api-suite-0123456789"
DEFAULT_USER_PASSWORD = "correct horse battery staple"

API_DIR = Path(__file__).resolve().parents[1]


def _alembic_config(url: str) -> Config:
    cfg = Config(str(API_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


@pytest.fixture(scope="session")
def test_database_url() -> str:
    settings = get_settings()
    if settings.test_database_url == settings.database_url:
        pytest.exit(
            "TEST_DATABASE_URL must differ from DATABASE_URL; refusing to touch the dev DB."
        )
    return settings.test_database_url


@pytest.fixture(scope="session")
def migrated_db(test_database_url: str) -> Iterator[str]:
    """Migrate the test DB from scratch once per run.

    Goes base → head → base → head so every revision's downgrade() is exercised too.
    """
    cfg = _alembic_config(test_database_url)
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    yield test_database_url


@pytest_asyncio.fixture
async def db(migrated_db: str) -> AsyncIterator[AsyncSession]:
    """A session inside an outer transaction that is rolled back after the test.

    Code under test may commit or use savepoints; nothing reaches the database for real.
    """
    engine = create_async_engine(migrated_db, poolclass=NullPool)
    async with engine.connect() as conn:
        outer = await conn.begin()
        session = AsyncSession(
            bind=conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
        )
        try:
            yield session
        finally:
            await session.close()
            await outer.rollback()
    await engine.dispose()


def build_settings(**overrides: Any) -> Settings:
    """Test settings: no `.env` file, the real DB URLs, and a known JWT secret.

    `_env_file` is a pydantic-settings init option, not a field, so it goes through the mapping
    to keep the call type-clean (see `tests/test_config.py`).
    """
    base = get_settings()
    options: dict[str, Any] = {
        "_env_file": None,
        "database_url": base.database_url,
        "test_database_url": base.test_database_url,
        "cors_origins": base.cors_origins,
        "jwt_secret": TEST_JWT_SECRET,
        "jwt_algorithm": "HS256",
        "session_ttl_days": 7,
        "session_cookie_name": "sahi_session",
        "cookie_secure": False,
        **overrides,
    }
    return Settings(**options)


@pytest.fixture
def settings() -> Settings:
    return build_settings()


@pytest.fixture
def app_factory(db: AsyncSession) -> Callable[[Settings], FastAPI]:
    """Build an app for `settings` whose requests use the test's rolled-back `db` session."""

    def make(app_settings: Settings) -> FastAPI:
        app = create_app(app_settings)

        async def _session_override() -> AsyncIterator[AsyncSession]:
            yield db

        app.dependency_overrides[get_session] = _session_override
        app.dependency_overrides[get_settings] = lambda: app_settings
        return app

    return make


@pytest.fixture
def app(app_factory: Callable[[Settings], FastAPI], settings: Settings) -> FastAPI:
    return app_factory(settings)


@pytest_asyncio.fixture
async def client(app: FastAPI) -> AsyncIterator[httpx2.AsyncClient]:
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app), base_url="http://test"
    ) as http_client:
        yield http_client


@pytest.fixture
def user_password() -> str:
    """The password `user_factory` gives users unless told otherwise."""
    return DEFAULT_USER_PASSWORD


@pytest.fixture
def user_factory(db: AsyncSession) -> Callable[..., Awaitable[User]]:
    """Async callable that creates a user through `UserRepository` with a real argon2 hash.

    Keyword arguments: `email` (default: unique), `password` (default: `user_password`),
    `display_name` (default: "Test User").
    """
    hasher = PasswordHasher()

    async def create(
        *,
        email: str | None = None,
        password: str = DEFAULT_USER_PASSWORD,
        display_name: str = "Test User",
    ) -> User:
        from sahi_deal.db.repositories.users import UserRepository

        return await UserRepository(db).create(
            email=email or f"user-{uuid4().hex[:12]}@example.com",
            password_hash=hasher.hash(password),
            display_name=display_name,
        )

    return create


@pytest.fixture
def token_codec(settings: Settings) -> TokenCodec:
    """Encodes tokens the `app` fixture accepts (same secret, algorithm and TTL)."""
    return TokenCodec(
        secret=settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
        ttl=timedelta(days=settings.session_ttl_days),
    )
