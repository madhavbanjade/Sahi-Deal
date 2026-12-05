"""The request transaction is committed before the response is returned.

Unlike the other API tests, this one does not override `get_session`: the real session
dependency runs against the test database (the engine is pointed at it by patching the
settings `get_engine` reads), and a separate connection checks the row.
"""

import uuid
from collections.abc import AsyncIterator, MutableMapping
from typing import Any

import httpx2
import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from starlette.types import Receive, Scope, Send

from sahi_deal.config import get_settings
from sahi_deal.db import session as session_module
from sahi_deal.main import create_app
from tests.conftest import build_settings


@pytest_asyncio.fixture
async def checker_engine(migrated_db: str) -> AsyncIterator[AsyncEngine]:
    """A separate engine, used to look at what is really committed."""
    engine = create_async_engine(migrated_db)
    yield engine
    await engine.dispose()


async def _count_users(engine: AsyncEngine, email: str) -> int:
    async with engine.connect() as conn:
        count = await conn.scalar(
            text("SELECT count(*) FROM users WHERE email = :email"), {"email": email}
        )
    return int(count or 0)


async def test_signup_is_committed_before_the_response_starts(
    migrated_db: str, monkeypatch: pytest.MonkeyPatch, checker_engine: AsyncEngine
) -> None:
    """The row is visible to another connection when `http.response.start` is sent.

    httpx2's ASGITransport awaits the whole app before it builds the response, so a check after
    `post()` returns cannot tell "committed before the response" from "committed after it".
    The check therefore happens inside the ASGI `send`, on the response start message.
    """
    settings = build_settings(database_url=migrated_db)
    assert settings.database_url != get_settings().database_url
    monkeypatch.setattr(session_module, "get_settings", lambda: settings)
    session_module.get_engine.cache_clear()

    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    email = f"commit-{uuid.uuid4().hex[:12]}@example.com"
    counts_at_response_start: list[int] = []

    async def observing_app(scope: Scope, receive: Receive, send: Send) -> None:
        async def observing_send(message: MutableMapping[str, Any]) -> None:
            if message["type"] == "http.response.start":
                counts_at_response_start.append(await _count_users(checker_engine, email))
            await send(message)

        await app(scope, receive, observing_send)

    try:
        async with httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=observing_app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/auth/signup",
                json={
                    "email": email,
                    "password": "correct horse battery",
                    "display_name": "Commit",
                },
            )

        assert response.status_code == 201
        assert counts_at_response_start == [1]
    finally:
        await session_module.get_engine().dispose()
        session_module.get_engine.cache_clear()
        async with checker_engine.begin() as conn:
            await conn.execute(text("DELETE FROM users WHERE email = :email"), {"email": email})

    assert await _count_users(checker_engine, email) == 0
