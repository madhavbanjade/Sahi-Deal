"""Shared FastAPI dependencies.

Settings are always read through `Depends(get_settings)` (never by calling it), so tests can
override `get_settings` and `get_session`.

Routes get the signed-in user through `CurrentUser` (401 when there is none) or
`OptionalUser` (None when there is none).

The request's session is taken with `Depends(get_session, scope="function")`. With the default
("request") scope FastAPI closes yield dependencies only after the response has been sent, so the
transaction would commit after the client already had the 201 and its session cookie: a failed
commit would leave a cookie for a user that doesn't exist, and a quick follow-up request could race
the commit. With `scope="function"` the dependency closes as soon as the route returns, before the
response is sent: the transaction commits then, and an exception raised in the route (a
`DomainError` included) rolls it back on its way to the exception handlers in `main.py`.
"""

from datetime import timedelta
from typing import Annotated

import httpx2
from fastapi import Depends
from fastapi.security import APIKeyCookie
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.config import SESSION_COOKIE_NAME, Settings, get_settings
from sahi_deal.db.models import User
from sahi_deal.db.session import get_session
from sahi_deal.services.auth import AuthService
from sahi_deal.services.deals import DealService
from sahi_deal.services.errors import NotAuthenticatedError, ServiceUnavailableError
from sahi_deal.services.google import GoogleOAuth
from sahi_deal.services.security import TokenCodec

# Reads the session cookie and documents it in OpenAPI. `auto_error=False`: a missing cookie
# yields None and the caller decides whether that is an error. `api/auth.py` sets and clears the
# cookie under the same `SESSION_COOKIE_NAME`.
session_cookie = APIKeyCookie(name=SESSION_COOKIE_NAME, auto_error=False)


def get_token_codec(settings: Annotated[Settings, Depends(get_settings)]) -> TokenCodec:
    """A session token codec configured from the settings."""
    return TokenCodec(
        secret=settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
        ttl=timedelta(days=settings.session_ttl_days),
    )


def get_auth_service(
    # scope="function": commit (or roll back) before the response is sent; see the module docstring.
    session: Annotated[AsyncSession, Depends(get_session, scope="function")],
    tokens: Annotated[TokenCodec, Depends(get_token_codec)],
) -> AuthService:
    """An `AuthService` bound to the request's session."""
    return AuthService(session, tokens)


def get_google_transport() -> httpx2.AsyncBaseTransport | None:
    """The HTTP transport for Google's token endpoint: the real network (tests override it)."""
    return None


def get_google_oauth(
    settings: Annotated[Settings, Depends(get_settings)],
    transport: Annotated[httpx2.AsyncBaseTransport | None, Depends(get_google_transport)],
) -> GoogleOAuth:
    """Raises `ServiceUnavailableError` (503) until the Google client id and secret are set."""
    if not settings.google_client_id or settings.google_client_secret is None:
        raise ServiceUnavailableError("Google sign-in is not set up")
    return GoogleOAuth(
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret.get_secret_value(),
        redirect_uri=settings.google_redirect_uri,
        transport=transport,
    )


def get_deal_service(
    session: Annotated[AsyncSession, Depends(get_session, scope="function")],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DealService:
    return DealService(session, settings.min_subcategory_offers)


async def current_user_optional(
    token: Annotated[str | None, Depends(session_cookie)],
    auth: Annotated[AuthService, Depends(get_auth_service)],
) -> User | None:
    """The signed-in user, or None for a missing, invalid or expired cookie or a deleted user.

    Never raises 401.
    """
    return await auth.user_from_token(token)


async def current_user(
    user: Annotated[User | None, Depends(current_user_optional)],
) -> User:
    """The signed-in user. Raises `NotAuthenticatedError` (401) when there is none."""
    if user is None:
        raise NotAuthenticatedError()
    return user


CurrentUser = Annotated[User, Depends(current_user)]
OptionalUser = Annotated[User | None, Depends(current_user_optional)]
