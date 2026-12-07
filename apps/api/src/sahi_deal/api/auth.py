"""Google sign-in, log out and the current user. The session is a JWT in an httpOnly cookie."""

import secrets
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Cookie, Depends, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict, EmailStr, StringConstraints

from sahi_deal.api.deps import CurrentUser, get_auth_service, get_google_oauth
from sahi_deal.config import SESSION_COOKIE_NAME, Settings, get_settings
from sahi_deal.services.auth import AuthService
from sahi_deal.services.google import GoogleOAuth, GoogleProfile, GoogleSignInError

router = APIRouter(prefix="/auth", tags=["auth"])
# Only mounted when `enable_test_login` is on (the e2e suite); never in the OpenAPI spec.
test_router = APIRouter(prefix="/auth", include_in_schema=False)

_SECONDS_PER_DAY = 24 * 60 * 60
# Holds "<state>|<next path>" between /google/start and /google/callback.
STATE_COOKIE = "sahi_oauth"
_STATE_PATH = "/auth/google"
_STATE_TTL = 10 * 60


class UserResponse(BaseModel):
    """A user as the API shows it."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    display_name: str
    avatar_url: str | None
    created_at: datetime


class ErrorResponse(BaseModel):
    """The body of every non-validation error."""

    detail: str


class TestLoginRequest(BaseModel):
    email: Annotated[EmailStr, StringConstraints(max_length=254)]
    name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] = "Test User"


def _error(description: str) -> dict[str, Any]:
    return {"model": ErrorResponse, "description": description}


def _set_session_cookie(response: Response, token: str, settings: Settings) -> None:
    """`HttpOnly; SameSite=Lax; Path=/`, no Domain, `Secure` only when configured."""
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=settings.session_ttl_days * _SECONDS_PER_DAY,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )


def _clear_session_cookie(response: Response, settings: Settings) -> None:
    """Expire the session cookie (`Max-Age=0`) with the name, path and flags it was set with."""
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )


def _safe_next(path: str | None) -> str:
    """`path` if it is a path on the web app, else "/": never an open redirect."""
    if not path or not path.startswith("/") or path.startswith(("//", "/\\")):
        return "/"
    return path


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
GoogleDep = Annotated[GoogleOAuth, Depends(get_google_oauth)]


@router.get(
    "/google/start",
    status_code=302,
    response_class=RedirectResponse,
    operation_id="google_start",
    responses={503: _error("Google sign-in is not set up")},
)
async def google_start(google: GoogleDep, settings: SettingsDep, next: str = "/") -> Response:
    """Send the browser to Google's account chooser; it comes back to /auth/google/callback."""
    state = secrets.token_urlsafe(24)
    response = RedirectResponse(google.authorization_url(state), status_code=302)
    response.set_cookie(
        key=STATE_COOKIE,
        value=f"{state}|{_safe_next(next)}",
        max_age=_STATE_TTL,
        path=_STATE_PATH,
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )
    return response


@router.get(
    "/google/callback",
    status_code=302,
    response_class=RedirectResponse,
    operation_id="google_callback",
)
async def google_callback(
    google: GoogleDep,
    auth: AuthServiceDep,
    settings: SettingsDep,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    sahi_oauth: Annotated[str | None, Cookie()] = None,
) -> Response:
    """Finish sign-in and return to the page it started from (`?signin=failed` on failure)."""
    expected, _, next_path = (sahi_oauth or "").partition("|")
    next_path = _safe_next(next_path)
    profile: GoogleProfile | None = None
    if code and state and expected and not error and secrets.compare_digest(state, expected):
        try:
            profile = await google.profile(code)
        except GoogleSignInError:
            profile = None
    if profile is None:
        separator = "&" if "?" in next_path else "?"
        response = RedirectResponse(f"{settings.web_url}{next_path}{separator}signin=failed", 302)
    else:
        user = await auth.sign_in(profile)
        response = RedirectResponse(f"{settings.web_url}{next_path}", 302)
        _set_session_cookie(response, auth.issue_token(user), settings)
    response.delete_cookie(STATE_COOKIE, path=_STATE_PATH)
    return response


@router.post("/logout", status_code=204, response_class=Response, operation_id="logout")
async def logout(settings: SettingsDep) -> Response:
    """Sign out by clearing the session cookie. Succeeds without a session too."""
    response = Response(status_code=204)
    _clear_session_cookie(response, settings)
    return response


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=200,
    operation_id="get_me",
    responses={401: _error("Not authenticated")},
)
async def get_me(user: CurrentUser) -> UserResponse:
    """The signed-in user."""
    return UserResponse.model_validate(user)


@test_router.post("/test-login", response_model=UserResponse, status_code=200)
async def test_login(
    body: TestLoginRequest, response: Response, auth: AuthServiceDep, settings: SettingsDep
) -> UserResponse:
    """Sign in as `email` without Google (e2e only)."""
    user = await auth.sign_in(
        GoogleProfile(sub=f"test:{body.email}", email=body.email, name=body.name, avatar_url=None)
    )
    _set_session_cookie(response, auth.issue_token(user), settings)
    return UserResponse.model_validate(user)
