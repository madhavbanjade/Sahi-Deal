"""The `current_user` dependency (`CurrentUser`) and its optional variant (`OptionalUser`).

The tests run against a probe app: the real app from `app_factory(settings)` plus two
test-only routes, `/probe/required` and `/probe/optional`. No production route is involved.
`CurrentUser` / `OptionalUser` are imported lazily on the first request, so this module
still collects while they don't exist yet and each test fails on its own.
"""

from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx2
import pytest_asyncio
from fastapi import FastAPI

from sahi_deal.config import Settings
from sahi_deal.db.models import User
from sahi_deal.services.security import TokenCodec

COOKIE = "sahi_session"

UserFactory = Callable[..., Awaitable[User]]


def _add_probe_routes(app: FastAPI) -> None:
    """Register the test-only routes that depend on `CurrentUser` and `OptionalUser`."""
    from sahi_deal.api.deps import CurrentUser, OptionalUser

    @app.get("/probe/required")
    async def probe_required(user: CurrentUser) -> dict[str, Any]:  # pyright: ignore[reportUnusedFunction]
        return {"id": user.id}

    @app.get("/probe/optional")
    async def probe_optional(user: OptionalUser) -> dict[str, Any]:  # pyright: ignore[reportUnusedFunction]
        return {"id": user.id if user else None}


Probe = Callable[[str, str | None], Awaitable[httpx2.Response]]


@pytest_asyncio.fixture
async def probe(
    app_factory: Callable[[Settings], FastAPI], settings: Settings
) -> AsyncIterator[Probe]:
    """Async callable `probe(path, token)`: GET a probe route, sending `token` as the cookie.

    The probe routes are registered on the first call, inside the test body, so a missing
    `CurrentUser` / `OptionalUser` fails each test with ImportError instead of a setup error.
    """
    app = app_factory(settings)
    registered = False

    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app), base_url="http://test"
    ) as http_client:

        async def get(path: str, token: str | None) -> httpx2.Response:
            nonlocal registered
            if not registered:
                _add_probe_routes(app)
                registered = True
            headers = {"Cookie": f"{COOKIE}={token}"} if token is not None else {}
            return await http_client.get(path, headers=headers)

        yield get


def _expired_token(token_codec: TokenCodec, user: User) -> str:
    """A token issued 8 days ago, so past the 7-day TTL."""
    return token_codec.encode(user.id, now=datetime.now(UTC) - timedelta(days=8))


# --- required -------------------------------------------------------------------------------


async def test_current_user_without_cookie_returns_401(probe: Probe) -> None:
    response = await probe("/probe/required", None)

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


async def test_current_user_with_valid_cookie_returns_user(
    probe: Probe, user_factory: UserFactory, token_codec: TokenCodec
) -> None:
    user = await user_factory()

    response = await probe("/probe/required", token_codec.encode(user.id))

    assert response.status_code == 200
    assert response.json() == {"id": user.id}


async def test_current_user_with_expired_cookie_returns_401(
    probe: Probe, user_factory: UserFactory, token_codec: TokenCodec
) -> None:
    user = await user_factory()

    response = await probe("/probe/required", _expired_token(token_codec, user))

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


# --- optional -------------------------------------------------------------------------------


async def test_current_user_optional_without_cookie_returns_none(
    probe: Probe,
) -> None:
    response = await probe("/probe/optional", None)

    assert response.status_code == 200
    assert response.json() == {"id": None}


async def test_current_user_optional_with_valid_cookie_returns_user(
    probe: Probe, user_factory: UserFactory, token_codec: TokenCodec
) -> None:
    user = await user_factory()

    response = await probe("/probe/optional", token_codec.encode(user.id))

    assert response.status_code == 200
    assert response.json() == {"id": user.id}


async def test_current_user_optional_with_expired_cookie_returns_none(
    probe: Probe, user_factory: UserFactory, token_codec: TokenCodec
) -> None:
    user = await user_factory()

    response = await probe("/probe/optional", _expired_token(token_codec, user))

    assert response.status_code == 200
    assert response.json() == {"id": None}
