"""CORS: the web app's origins may call the API with cookies; other origins may not.

The app under test is built from explicit settings, so the tests don't depend on the
developer's local `CORS_ORIGINS` in `apps/api/.env`.
"""

import httpx2
import pytest
from fastapi import FastAPI
from pydantic import ValidationError

from sahi_deal.config import Settings
from sahi_deal.main import create_app

WEB_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
UNKNOWN_ORIGIN = "https://evil.example"


@pytest.fixture
def app() -> FastAPI:
    return create_app(Settings(cors_origins=WEB_ORIGINS))


def _client(asgi_app: FastAPI) -> httpx2.AsyncClient:
    return httpx2.AsyncClient(transport=httpx2.ASGITransport(app=asgi_app), base_url="http://test")


async def _preflight(asgi_app: FastAPI, origin: str) -> httpx2.Response:
    async with _client(asgi_app) as client:
        return await client.options(
            "/health",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )


def test_cors_default_origins_are_the_local_web_dev_server() -> None:
    assert Settings.model_fields["cors_origins"].default == WEB_ORIGINS


def test_cors_origins_reject_wildcard() -> None:
    with pytest.raises(ValidationError):
        Settings(cors_origins=["*"])


def test_cors_origins_strip_trailing_slash() -> None:
    settings = Settings(cors_origins=["http://localhost:3000/"])

    assert settings.cors_origins == ["http://localhost:3000"]


@pytest.mark.parametrize("origin", WEB_ORIGINS)
async def test_cors_preflight_from_web_origin_is_allowed(app: FastAPI, origin: str) -> None:
    response = await _preflight(app, origin)

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == origin
    allowed_methods = {
        m.strip() for m in response.headers.get("access-control-allow-methods", "").split(",")
    }
    # PUT saves an offer (PUT /me/saved/{id}).
    assert {"GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"} <= allowed_methods
    assert "content-type" in response.headers.get("access-control-allow-headers", "").lower()


async def test_cors_preflight_allows_credentials(app: FastAPI) -> None:
    response = await _preflight(app, WEB_ORIGINS[0])

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-credentials") == "true"


async def test_cors_preflight_from_unknown_origin_is_rejected(app: FastAPI) -> None:
    response = await _preflight(app, UNKNOWN_ORIGIN)

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


async def test_cors_get_from_web_origin_echoes_origin_header(app: FastAPI) -> None:
    async with _client(app) as client:
        response = await client.get("/health", headers={"Origin": WEB_ORIGINS[0]})

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == WEB_ORIGINS[0]
    assert response.headers.get("access-control-allow-credentials") == "true"


async def test_cors_get_from_unknown_origin_has_no_allow_origin_header(app: FastAPI) -> None:
    async with _client(app) as client:
        response = await client.get("/health", headers={"Origin": UNKNOWN_ORIGIN})

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


async def test_cors_origins_come_from_settings() -> None:
    custom_app = create_app(Settings(cors_origins=["https://example.test"]))

    allowed = await _preflight(custom_app, "https://example.test")
    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == "https://example.test"

    default_origin = await _preflight(custom_app, WEB_ORIGINS[0])
    assert default_origin.status_code == 400
    assert "access-control-allow-origin" not in default_origin.headers
