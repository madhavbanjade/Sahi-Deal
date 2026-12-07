"""The `DomainError` handler: each error class maps to its status and a `{"detail": ...}` body.

The tests run against a probe app: the real app from `app_factory(settings)` plus test-only
routes that raise each error.
"""

from collections.abc import AsyncIterator, Callable

import httpx2
import pytest
import pytest_asyncio
from fastapi import FastAPI

from sahi_deal.config import Settings
from sahi_deal.services.errors import (
    ConflictError,
    DomainError,
    ForbiddenError,
    NotFoundError,
    ServiceUnavailableError,
)


@pytest_asyncio.fixture
async def probe_client(
    app_factory: Callable[[Settings], FastAPI], settings: Settings
) -> AsyncIterator[httpx2.AsyncClient]:
    app = app_factory(settings)

    @app.get("/probe/forbidden")
    async def forbidden() -> None:  # pyright: ignore[reportUnusedFunction]
        raise ForbiddenError()

    @app.get("/probe/not-found")
    async def not_found() -> None:  # pyright: ignore[reportUnusedFunction]
        raise NotFoundError()

    @app.get("/probe/conflict")
    async def conflict() -> None:  # pyright: ignore[reportUnusedFunction]
        raise ConflictError()

    @app.get("/probe/unavailable")
    async def unavailable() -> None:  # pyright: ignore[reportUnusedFunction]
        raise ServiceUnavailableError()

    @app.get("/probe/domain")
    async def domain() -> None:  # pyright: ignore[reportUnusedFunction]
        raise DomainError("boom")

    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app), base_url="http://test"
    ) as http_client:
        yield http_client


@pytest.mark.parametrize(
    ("path", "status", "detail"),
    [
        ("/probe/forbidden", 403, ForbiddenError.default_detail),
        ("/probe/not-found", 404, NotFoundError.default_detail),
        ("/probe/conflict", 409, ConflictError.default_detail),
        ("/probe/unavailable", 503, ServiceUnavailableError.default_detail),
        ("/probe/domain", 400, "boom"),
    ],
    ids=["forbidden", "not_found", "conflict", "unavailable", "base_domain_error"],
)
async def test_domain_error_maps_to_status_and_detail_body(
    probe_client: httpx2.AsyncClient, path: str, status: int, detail: str
) -> None:
    response = await probe_client.get(path)

    assert response.status_code == status
    assert response.json() == {"detail": detail}
