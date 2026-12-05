"""/auth/signup, /auth/login, /auth/logout and /auth/me: the HTTP contract and session cookie.

The `client` fixture talks to an app wired to the test's rolled-back `db` session and to test
settings with `cookie_secure=False`, so the client's cookie jar keeps the session cookie over
`http://test`. Cookie attributes are checked by parsing the `Set-Cookie` header directly.
"""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx2
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.config import Settings
from sahi_deal.db.models import User
from sahi_deal.services.security import TokenCodec

COOKIE = "sahi_session"
PASSWORD = "s3cret-pass-word"
SEVEN_DAYS = 7 * 24 * 60 * 60
USER_KEYS = {"id", "email", "display_name", "created_at"}

UserFactory = Callable[..., Awaitable[User]]


def _session_cookie(response: httpx2.Response) -> tuple[str, dict[str, str]]:
    """Return the value and attributes (lower-cased names) of the `sahi_session` Set-Cookie."""
    for header in response.headers.get_list("set-cookie"):
        name_value, *attr_parts = (part.strip() for part in header.split(";"))
        name, _, value = name_value.partition("=")
        if name != COOKIE:
            continue
        attrs: dict[str, str] = {}
        for part in attr_parts:
            key, _, attr_value = part.partition("=")
            attrs[key.strip().lower()] = attr_value.strip()
        return value.strip('"'), attrs
    raise AssertionError(f"no {COOKIE} Set-Cookie header in {response.headers!r}")


def _auth_header(token: str) -> dict[str, str]:
    return {"Cookie": f"{COOKIE}={token}"}


async def _signup(
    client: httpx2.AsyncClient,
    email: str = "asha@example.com",
    password: str = PASSWORD,
    display_name: str = "Asha",
) -> httpx2.Response:
    return await client.post(
        "/auth/signup",
        json={"email": email, "password": password, "display_name": display_name},
    )


# --- signup -----------------------------------------------------------------------------------


async def test_signup_returns_201_with_user_and_session_cookie(
    client: httpx2.AsyncClient, token_codec: TokenCodec
) -> None:
    response = await _signup(client, email="asha@example.com", display_name="Asha")

    assert response.status_code == 201
    body = response.json()
    assert set(body) == USER_KEYS
    assert isinstance(body["id"], int)
    assert body["email"] == "asha@example.com"
    assert body["display_name"] == "Asha"
    datetime.fromisoformat(body["created_at"])
    token, _ = _session_cookie(response)
    assert token_codec.decode(token) == body["id"]


async def test_signup_cookie_is_httponly_samesite_lax_7_days(client: httpx2.AsyncClient) -> None:
    response = await _signup(client)

    assert response.status_code == 201
    _, attrs = _session_cookie(response)
    assert "httponly" in attrs
    assert attrs.get("samesite", "").lower() == "lax"
    assert attrs.get("path") == "/"
    assert attrs.get("max-age") == str(SEVEN_DAYS)
    assert "secure" not in attrs
    assert "domain" not in attrs


async def test_signup_response_has_no_password_hash(client: httpx2.AsyncClient) -> None:
    response = await _signup(client, password=PASSWORD)

    assert response.status_code == 201
    assert "password_hash" not in response.json()
    assert "password" not in response.json()
    assert "$argon2" not in response.text
    assert PASSWORD not in response.text


async def test_signup_duplicate_email_returns_409(
    client: httpx2.AsyncClient, user_factory: UserFactory
) -> None:
    await user_factory(email="taken@example.com")

    response = await _signup(client, email="taken@example.com")

    assert response.status_code == 409
    assert response.json() == {"detail": "Email is already registered"}
    assert "set-cookie" not in response.headers


async def test_signup_duplicate_email_case_insensitive_returns_409(
    client: httpx2.AsyncClient,
) -> None:
    first = await _signup(client, email="case@example.com")
    assert first.status_code == 201

    response = await _signup(client, email="CASE@Example.com")

    assert response.status_code == 409
    assert response.json() == {"detail": "Email is already registered"}


async def test_signup_invalid_email_returns_422(client: httpx2.AsyncClient) -> None:
    response = await _signup(client, email="not-an-email")

    assert response.status_code == 422
    detail: list[dict[str, Any]] = response.json()["detail"]
    assert any(error["loc"][-1] == "email" for error in detail)


async def test_signup_short_password_returns_422(client: httpx2.AsyncClient) -> None:
    response = await _signup(client, password="x" * 7)

    assert response.status_code == 422
    assert any(error["loc"][-1] == "password" for error in response.json()["detail"])

    # 8 characters is the inclusive lower bound.
    accepted = await _signup(client, email="eight@example.com", password="x" * 8)
    assert accepted.status_code == 201


async def test_signup_blank_display_name_returns_422(client: httpx2.AsyncClient) -> None:
    response = await _signup(client, display_name="   ")

    assert response.status_code == 422
    assert any(error["loc"][-1] == "display_name" for error in response.json()["detail"])


def _email_of_length(length: int) -> str:
    """A syntactically valid address exactly `length` characters long (64-char local part,
    63-char domain labels), so only the overall length limit can reject it."""
    local = "a" * 64
    labels = ["b" * 63, "c" * 63]
    tail_length = length - len(local) - 1 - sum(len(label) + 1 for label in labels) - len(".com")
    assert 1 <= tail_length <= 63, "length out of range for this helper"
    email = f"{local}@{'.'.join([*labels, 'd' * tail_length])}.com"
    assert len(email) == length
    return email


async def test_signup_password_of_129_characters_returns_422(client: httpx2.AsyncClient) -> None:
    response = await _signup(client, password="x" * 129)

    assert response.status_code == 422
    assert any(error["loc"][-1] == "password" for error in response.json()["detail"])


async def test_signup_password_of_128_characters_returns_201(client: httpx2.AsyncClient) -> None:
    response = await _signup(client, password="x" * 128)

    assert response.status_code == 201


async def test_signup_email_over_254_characters_returns_422(client: httpx2.AsyncClient) -> None:
    response = await _signup(client, email=_email_of_length(255))

    assert response.status_code == 422
    assert any(error["loc"][-1] == "email" for error in response.json()["detail"])


async def test_signup_email_of_254_characters_returns_201(client: httpx2.AsyncClient) -> None:
    email = _email_of_length(254)

    response = await _signup(client, email=email)

    assert response.status_code == 201
    assert response.json()["email"] == email


async def test_signup_display_name_of_81_characters_returns_422(
    client: httpx2.AsyncClient,
) -> None:
    response = await _signup(client, display_name="n" * 81)

    assert response.status_code == 422
    assert any(error["loc"][-1] == "display_name" for error in response.json()["detail"])


async def test_signup_display_name_of_80_characters_returns_201(
    client: httpx2.AsyncClient,
) -> None:
    response = await _signup(client, display_name="n" * 80)

    assert response.status_code == 201
    assert response.json()["display_name"] == "n" * 80


async def test_signup_whitespace_only_display_name_returns_422(
    client: httpx2.AsyncClient,
) -> None:
    response = await _signup(client, display_name=" \t\n ")

    assert response.status_code == 422
    assert any(error["loc"][-1] == "display_name" for error in response.json()["detail"])


# --- login ------------------------------------------------------------------------------------


async def test_login_returns_200_with_user_and_session_cookie(
    client: httpx2.AsyncClient, user_factory: UserFactory, token_codec: TokenCodec
) -> None:
    user = await user_factory(email="login@example.com", password=PASSWORD, display_name="Lo")

    response = await client.post(
        "/auth/login", json={"email": "login@example.com", "password": PASSWORD}
    )

    assert response.status_code == 200
    body = response.json()
    assert set(body) == USER_KEYS
    assert body["id"] == user.id
    assert body["email"] == "login@example.com"
    assert body["display_name"] == "Lo"
    token, attrs = _session_cookie(response)
    assert token_codec.decode(token) == user.id
    assert "httponly" in attrs
    assert attrs.get("samesite", "").lower() == "lax"
    assert attrs.get("max-age") == str(SEVEN_DAYS)


async def test_login_wrong_password_returns_401(
    client: httpx2.AsyncClient, user_factory: UserFactory
) -> None:
    await user_factory(email="login@example.com", password=PASSWORD)

    response = await client.post(
        "/auth/login", json={"email": "login@example.com", "password": "wrong-password"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid email or password"}
    assert "set-cookie" not in response.headers


async def test_login_unknown_email_returns_401_same_detail(client: httpx2.AsyncClient) -> None:
    response = await client.post(
        "/auth/login", json={"email": "nobody@example.com", "password": PASSWORD}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid email or password"}
    assert "set-cookie" not in response.headers


async def test_login_email_is_case_insensitive(
    client: httpx2.AsyncClient, user_factory: UserFactory
) -> None:
    user = await user_factory(email="mixed@example.com", password=PASSWORD)

    response = await client.post(
        "/auth/login", json={"email": "MIXED@Example.COM", "password": PASSWORD}
    )

    assert response.status_code == 200
    assert response.json()["id"] == user.id


async def test_login_password_of_129_characters_returns_422(client: httpx2.AsyncClient) -> None:
    response = await client.post(
        "/auth/login", json={"email": "login@example.com", "password": "x" * 129}
    )

    assert response.status_code == 422
    assert any(error["loc"][-1] == "password" for error in response.json()["detail"])
    assert "set-cookie" not in response.headers


async def test_login_empty_password_returns_422(client: httpx2.AsyncClient) -> None:
    response = await client.post("/auth/login", json={"email": "login@example.com", "password": ""})

    assert response.status_code == 422
    assert any(error["loc"][-1] == "password" for error in response.json()["detail"])
    assert "set-cookie" not in response.headers


async def test_login_invalid_email_returns_422(client: httpx2.AsyncClient) -> None:
    response = await client.post(
        "/auth/login", json={"email": "not-an-email", "password": PASSWORD}
    )

    assert response.status_code == 422
    assert any(error["loc"][-1] == "email" for error in response.json()["detail"])
    assert "set-cookie" not in response.headers


# --- logout -----------------------------------------------------------------------------------


async def test_logout_returns_204_and_clears_cookie(
    client: httpx2.AsyncClient, user_factory: UserFactory, token_codec: TokenCodec
) -> None:
    user = await user_factory()

    response = await client.post("/auth/logout", headers=_auth_header(token_codec.encode(user.id)))

    assert response.status_code == 204
    assert response.content == b""
    value, attrs = _session_cookie(response)
    assert value == ""
    assert attrs.get("max-age") == "0"
    assert attrs.get("path") == "/"


async def test_logout_without_cookie_returns_204(client: httpx2.AsyncClient) -> None:
    response = await client.post("/auth/logout")

    assert response.status_code == 204
    _, attrs = _session_cookie(response)
    assert attrs.get("max-age") == "0"


# --- me ---------------------------------------------------------------------------------------


async def test_me_with_session_cookie_returns_user(
    client: httpx2.AsyncClient, user_factory: UserFactory, token_codec: TokenCodec
) -> None:
    user = await user_factory(email="me@example.com", display_name="Me")

    response = await client.get("/auth/me", headers=_auth_header(token_codec.encode(user.id)))

    assert response.status_code == 200
    body = response.json()
    assert set(body) == USER_KEYS
    assert body["id"] == user.id
    assert body["email"] == "me@example.com"
    assert body["display_name"] == "Me"


async def test_me_after_signup_returns_user(client: httpx2.AsyncClient) -> None:
    signup = await _signup(client, email="fresh@example.com", display_name="Fresh")
    assert signup.status_code == 201

    # The client's cookie jar carries the session cookie from the signup response.
    response = await client.get("/auth/me")

    assert response.status_code == 200
    assert response.json() == signup.json()


async def test_me_after_logout_returns_401(client: httpx2.AsyncClient) -> None:
    signup = await _signup(client)
    assert signup.status_code == 201
    assert (await client.get("/auth/me")).status_code == 200

    logout = await client.post("/auth/logout")
    assert logout.status_code == 204

    response = await client.get("/auth/me")
    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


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
    assert response.json() == {"detail": "Not authenticated"}


async def test_me_with_tampered_cookie_returns_401(
    client: httpx2.AsyncClient, user_factory: UserFactory, token_codec: TokenCodec
) -> None:
    user = await user_factory()
    header, payload, signature = token_codec.encode(user.id).split(".")
    # Changing the first signature character always changes the decoded signature bytes.
    tampered_signature = ("B" if signature[0] == "A" else "A") + signature[1:]
    tampered = f"{header}.{payload}.{tampered_signature}"

    response = await client.get("/auth/me", headers=_auth_header(tampered))

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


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
    assert response.json() == {"detail": "Not authenticated"}


# --- settings and OpenAPI ---------------------------------------------------------------------


async def test_cookie_secure_flag_follows_settings(
    app_factory: Callable[[Settings], FastAPI], settings: Settings
) -> None:
    # Validated (not model_copy) so the secure/dev-secret rule still applies.
    secure_settings = Settings.model_validate(
        {
            **settings.model_dump(),
            "jwt_secret": "a-different-production-like-secret-0123456789",
            "cookie_secure": True,
        }
    )
    secure_app = app_factory(secure_settings)

    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=secure_app), base_url="http://test"
    ) as secure_client:
        response = await _signup(secure_client, email="secure@example.com")

    assert response.status_code == 201
    _, attrs = _session_cookie(response)
    assert "secure" in attrs
    assert "httponly" in attrs
    assert attrs.get("samesite", "").lower() == "lax"


async def test_auth_routes_in_openapi_with_operation_ids(client: httpx2.AsyncClient) -> None:
    response = await client.get("/openapi.json")

    assert response.status_code == 200
    spec: dict[str, Any] = response.json()
    expected = {
        ("/auth/signup", "post"): "signup",
        ("/auth/login", "post"): "login",
        ("/auth/logout", "post"): "logout",
        ("/auth/me", "get"): "get_me",
    }
    for (path, method), operation_id in expected.items():
        assert path in spec["paths"], f"{path} missing from OpenAPI"
        operation = spec["paths"][path][method]
        assert operation["operationId"] == operation_id
        assert operation["tags"] == ["auth"]

    user_schema = spec["components"]["schemas"]["UserResponse"]
    assert set(user_schema["properties"]) == USER_KEYS
    assert "password_hash" not in user_schema["properties"]
