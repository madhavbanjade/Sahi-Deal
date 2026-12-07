"""Google sign-in (/auth/google/*), /auth/logout, /auth/me and the session cookie.

Google's token endpoint is replaced by an `httpx2.MockTransport` through the
`get_google_transport` dependency, so no test reaches the network. Cookie attributes are read
from the `Set-Cookie` header directly.
"""

import base64
import json
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx2
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.api.deps import get_google_transport
from sahi_deal.config import Settings
from sahi_deal.db.models import User
from sahi_deal.services.security import TokenCodec
from tests.conftest import build_settings

COOKIE = "sahi_session"
STATE_COOKIE = "sahi_oauth"
SEVEN_DAYS = 7 * 24 * 60 * 60
USER_KEYS = {"id", "email", "display_name", "avatar_url", "created_at"}
CLIENT_ID = "test-client.apps.googleusercontent.com"
WEB = "http://web.test"

UserFactory = Callable[..., Awaitable[User]]


def _set_cookie(response: httpx2.Response, name: str) -> tuple[str, dict[str, str]]:
    """The value and attributes (lower-cased names) of the `name` Set-Cookie header."""
    for header in response.headers.get_list("set-cookie"):
        name_value, *attr_parts = (part.strip() for part in header.split(";"))
        key, _, value = name_value.partition("=")
        if key != name:
            continue
        attrs: dict[str, str] = {}
        for part in attr_parts:
            attr, _, attr_value = part.partition("=")
            attrs[attr.strip().lower()] = attr_value.strip()
        return value.strip('"'), attrs
    raise AssertionError(f"no {name} Set-Cookie header in {response.headers!r}")


def _auth_header(token: str) -> dict[str, str]:
    return {"Cookie": f"{COOKIE}={token}"}


def _id_token(**claims: Any) -> str:
    """An unsigned JWT-shaped token: the API trusts Google's TLS response, not a signature."""
    payload = {
        "iss": "https://accounts.google.com",
        "aud": CLIENT_ID,
        "sub": "google-123",
        "email": "asha@gmail.com",
        "email_verified": True,
        "name": "Asha Rai",
        "picture": "https://lh3.googleusercontent.com/a/asha",
        "exp": int(time.time()) + 600,
        **claims,
    }

    def part(data: dict[str, Any]) -> str:
        return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")

    return f"{part({'alg': 'RS256'})}.{part(payload)}.c2ln"


class FakeGoogle:
    """Answers the token exchange with `id_token`, and records what was sent."""

    def __init__(self) -> None:
        self.id_token = _id_token()
        self.requests: list[httpx2.Request] = []

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        assert str(request.url) == "https://oauth2.googleapis.com/token"
        return httpx2.Response(200, json={"id_token": self.id_token, "access_token": "at"})


@pytest.fixture
def google() -> FakeGoogle:
    return FakeGoogle()


@pytest.fixture
def google_settings() -> Settings:
    return build_settings(google_client_id=CLIENT_ID, google_client_secret="shh", web_url=WEB)


@pytest_asyncio.fixture
async def gclient(
    app_factory: Callable[[Settings], FastAPI], google_settings: Settings, google: FakeGoogle
) -> AsyncIterator[httpx2.AsyncClient]:
    app = app_factory(google_settings)
    app.dependency_overrides[get_google_transport] = lambda: httpx2.MockTransport(google.handler)
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app), base_url="http://test"
    ) as http_client:
        yield http_client


async def _sign_in(client: httpx2.AsyncClient, next_path: str = "/deals") -> httpx2.Response:
    """Run start and callback as a browser would; return the callback's response."""
    start = await client.get("/auth/google/start", params={"next": next_path})
    state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
    return await client.get("/auth/google/callback", params={"code": "c0de", "state": state})


# --- start ------------------------------------------------------------------------------------


async def test_start_redirects_to_google_with_a_state_cookie(gclient: httpx2.AsyncClient) -> None:
    response = await gclient.get("/auth/google/start", params={"next": "/deals/5"})

    assert response.status_code == 302
    url = urlsplit(response.headers["location"])
    assert (
        f"{url.scheme}://{url.netloc}{url.path}" == "https://accounts.google.com/o/oauth2/v2/auth"
    )
    query = parse_qs(url.query)
    assert query["client_id"] == [CLIENT_ID]
    assert query["redirect_uri"] == ["http://localhost:8000/auth/google/callback"]
    assert query["response_type"] == ["code"]
    assert query["scope"] == ["openid email profile"]
    value, attrs = _set_cookie(response, STATE_COOKIE)
    assert value.startswith(query["state"][0])
    assert "httponly" in attrs and attrs.get("samesite", "").lower() == "lax"


async def test_start_without_google_set_up_is_503(client: httpx2.AsyncClient) -> None:
    response = await client.get("/auth/google/start")

    assert response.status_code == 503
    assert response.json() == {"detail": "Google sign-in is not set up"}


# --- callback ---------------------------------------------------------------------------------


async def test_callback_creates_the_user_sets_the_session_and_returns_to_next(
    gclient: httpx2.AsyncClient, db: AsyncSession, google: FakeGoogle
) -> None:
    response = await _sign_in(gclient, "/deals/5")

    assert response.status_code == 302
    assert response.headers["location"] == f"{WEB}/deals/5"
    _, attrs = _set_cookie(response, COOKIE)
    assert "httponly" in attrs and attrs.get("max-age") == str(SEVEN_DAYS)
    user = await db.scalar(select(User).where(User.google_sub == "google-123"))
    assert user is not None
    assert (user.email, user.display_name, user.avatar_url) == (
        "asha@gmail.com",
        "Asha Rai",
        "https://lh3.googleusercontent.com/a/asha",
    )
    sent = parse_qs(google.requests[0].content.decode())
    assert sent["code"] == ["c0de"] and sent["client_secret"] == ["shh"]
    me = await gclient.get("/auth/me")
    assert me.status_code == 200 and set(me.json()) == USER_KEYS


async def test_signing_in_again_updates_the_same_user(
    gclient: httpx2.AsyncClient, db: AsyncSession, google: FakeGoogle
) -> None:
    await _sign_in(gclient)
    google.id_token = _id_token(name="Asha R.", picture=None)

    await _sign_in(gclient)

    users = list(await db.scalars(select(User).where(User.google_sub == "google-123")))
    assert len(users) == 1
    assert (users[0].display_name, users[0].avatar_url) == ("Asha R.", None)


async def test_callback_links_an_existing_account_with_the_same_email(
    gclient: httpx2.AsyncClient, db: AsyncSession, user_factory: UserFactory
) -> None:
    old = await user_factory(email="Asha@Gmail.com", google_sub=None)

    await _sign_in(gclient)

    await db.refresh(old)
    assert old.google_sub == "google-123"


@pytest.mark.parametrize(
    "claims",
    [
        {"aud": "someone-else"},
        {"iss": "https://evil.example.com"},
        {"email_verified": False},
        {"exp": int(time.time()) - 10},
    ],
)
async def test_callback_rejects_a_bad_id_token(
    gclient: httpx2.AsyncClient, db: AsyncSession, google: FakeGoogle, claims: dict[str, Any]
) -> None:
    google.id_token = _id_token(**claims)

    response = await _sign_in(gclient, "/saved")

    assert response.headers["location"] == f"{WEB}/saved?signin=failed"
    assert COOKIE not in response.headers.get("set-cookie", "")
    assert await db.scalar(select(User).where(User.google_sub == "google-123")) is None


async def test_callback_with_a_wrong_state_fails_without_asking_google(
    gclient: httpx2.AsyncClient, google: FakeGoogle
) -> None:
    await gclient.get("/auth/google/start", params={"next": "/"})

    response = await gclient.get("/auth/google/callback", params={"code": "c", "state": "forged"})

    assert response.status_code == 302
    assert response.headers["location"] == f"{WEB}/?signin=failed"
    assert google.requests == []


async def test_callback_when_the_user_closes_google_fails(gclient: httpx2.AsyncClient) -> None:
    start = await gclient.get("/auth/google/start", params={"next": "/deals"})
    state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]

    response = await gclient.get(
        "/auth/google/callback", params={"error": "access_denied", "state": state}
    )

    assert response.headers["location"] == f"{WEB}/deals?signin=failed"


@pytest.mark.parametrize("next_path", ["https://evil.example.com", "//evil.example.com", "deals"])
async def test_next_must_be_a_path_on_the_web_app(
    gclient: httpx2.AsyncClient, next_path: str
) -> None:
    response = await _sign_in(gclient, next_path)

    assert response.headers["location"] == f"{WEB}/"


# --- test login -------------------------------------------------------------------------------


async def test_test_login_is_off_by_default(client: httpx2.AsyncClient) -> None:
    response = await client.post("/auth/test-login", json={"email": "e2e@example.com"})

    assert response.status_code == 404


async def test_test_login_signs_in_when_enabled(
    app_factory: Callable[[Settings], FastAPI],
) -> None:
    app = app_factory(build_settings(enable_test_login=True))
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app), base_url="http://test"
    ) as test_client:
        response = await test_client.post(
            "/auth/test-login", json={"email": "e2e@example.com", "name": "E2E"}
        )
        me = await test_client.get("/auth/me")

    assert response.status_code == 200
    assert me.json()["email"] == "e2e@example.com"
    assert me.json()["display_name"] == "E2E"


# --- logout -----------------------------------------------------------------------------------


async def test_logout_returns_204_and_clears_cookie(
    client: httpx2.AsyncClient, user_factory: UserFactory, token_codec: TokenCodec
) -> None:
    user = await user_factory()

    response = await client.post("/auth/logout", headers=_auth_header(token_codec.encode(user.id)))

    assert response.status_code == 204
    assert response.content == b""
    value, attrs = _set_cookie(response, COOKIE)
    assert value == ""
    assert attrs.get("max-age") == "0"
    assert attrs.get("path") == "/"


async def test_logout_without_cookie_returns_204(client: httpx2.AsyncClient) -> None:
    response = await client.post("/auth/logout")

    assert response.status_code == 204
    _, attrs = _set_cookie(response, COOKIE)
    assert attrs.get("max-age") == "0"


async def test_me_after_logout_returns_401(gclient: httpx2.AsyncClient) -> None:
    await _sign_in(gclient)
    assert (await gclient.get("/auth/me")).status_code == 200

    assert (await gclient.post("/auth/logout")).status_code == 204

    response = await gclient.get("/auth/me")
    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


# --- me ---------------------------------------------------------------------------------------


async def test_me_with_session_cookie_returns_user(
    client: httpx2.AsyncClient, user_factory: UserFactory, token_codec: TokenCodec
) -> None:
    user = await user_factory(email="me@example.com", display_name="Me")

    response = await client.get("/auth/me", headers=_auth_header(token_codec.encode(user.id)))

    assert response.status_code == 200
    body = response.json()
    assert set(body) == USER_KEYS
    assert (body["id"], body["email"], body["display_name"]) == (user.id, "me@example.com", "Me")


async def test_me_without_cookie_returns_401(client: httpx2.AsyncClient) -> None:
    response = await client.get("/auth/me")

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


async def test_me_with_expired_cookie_returns_401(
    client: httpx2.AsyncClient, user_factory: UserFactory, token_codec: TokenCodec
) -> None:
    user = await user_factory()
    expired = token_codec.encode(user.id, now=datetime.now(UTC) - timedelta(days=8))

    response = await client.get("/auth/me", headers=_auth_header(expired))

    assert response.status_code == 401


async def test_me_with_tampered_cookie_returns_401(
    client: httpx2.AsyncClient, user_factory: UserFactory, token_codec: TokenCodec
) -> None:
    user = await user_factory()
    header, payload, signature = token_codec.encode(user.id).split(".")
    tampered_signature = ("B" if signature[0] == "A" else "A") + signature[1:]

    response = await client.get(
        "/auth/me", headers=_auth_header(f"{header}.{payload}.{tampered_signature}")
    )

    assert response.status_code == 401


async def test_me_for_deleted_user_returns_401(
    client: httpx2.AsyncClient,
    db: AsyncSession,
    user_factory: UserFactory,
    token_codec: TokenCodec,
) -> None:
    user = await user_factory()
    token = token_codec.encode(user.id)
    await db.delete(user)
    await db.flush()

    response = await client.get("/auth/me", headers=_auth_header(token))

    assert response.status_code == 401


# --- settings and OpenAPI ---------------------------------------------------------------------


async def test_cookie_secure_flag_follows_settings(
    app_factory: Callable[[Settings], FastAPI], google: FakeGoogle
) -> None:
    secure = build_settings(
        google_client_id=CLIENT_ID,
        google_client_secret="shh",
        web_url=WEB,
        jwt_secret="a-different-production-like-secret-0123456789",
        cookie_secure=True,
    )
    app = app_factory(secure)
    app.dependency_overrides[get_google_transport] = lambda: httpx2.MockTransport(google.handler)
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app), base_url="https://test"
    ) as secure_client:
        response = await _sign_in(secure_client)

    _, attrs = _set_cookie(response, COOKIE)
    assert "secure" in attrs and "httponly" in attrs


async def test_auth_routes_in_openapi_with_operation_ids(client: httpx2.AsyncClient) -> None:
    spec: dict[str, Any] = (await client.get("/openapi.json")).json()

    expected = {
        ("/auth/google/start", "get"): "google_start",
        ("/auth/google/callback", "get"): "google_callback",
        ("/auth/logout", "post"): "logout",
        ("/auth/me", "get"): "get_me",
    }
    for (path, method), operation_id in expected.items():
        assert spec["paths"][path][method]["operationId"] == operation_id
    assert "/auth/signup" not in spec["paths"] and "/auth/login" not in spec["paths"]
    assert "/auth/test-login" not in spec["paths"]
