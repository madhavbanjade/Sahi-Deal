"""Shared fixtures: a migrated test database and a session rolled back after each test."""

from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
import pytest_asyncio
from alembic import command
from alembic.config import Config
from sqlalchemy import NullPool
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from sahi_deal.config import get_settings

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
