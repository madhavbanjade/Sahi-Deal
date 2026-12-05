"""Async engine and session factory."""

from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from sahi_deal.config import get_settings


def make_engine(url: str) -> AsyncEngine:
    """Create an async engine for `url` (an asyncpg URL)."""
    return create_async_engine(url, echo=get_settings().sql_echo, pool_pre_ping=True)


def make_sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Sessions don't expire objects on commit, so returned models stay readable."""
    return async_sessionmaker(engine, expire_on_commit=False)


@lru_cache
def get_engine() -> AsyncEngine:
    """The process-wide engine for the main database."""
    return make_engine(get_settings().database_url)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: one session (and transaction) per request."""
    async with make_sessionmaker(get_engine())() as session, session.begin():
        yield session
