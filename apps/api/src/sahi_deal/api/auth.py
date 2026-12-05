"""Sign up, log in, log out and the current user. The session is a JWT in an httpOnly cookie."""

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from sahi_deal.api.deps import CurrentUser, get_auth_service
from sahi_deal.config import SESSION_COOKIE_NAME, Settings, get_settings
from sahi_deal.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])

_SECONDS_PER_DAY = 24 * 60 * 60

Email = Annotated[EmailStr, StringConstraints(strip_whitespace=True, max_length=254)]


class SignupRequest(BaseModel):
    """A new account. The password is kept exactly as typed (never stripped)."""

    email: Email
    password: Annotated[str, Field(min_length=8, max_length=128)]
    display_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
    ]


class LoginRequest(BaseModel):
    """Credentials for an existing account."""

    email: Email
    password: Annotated[str, Field(min_length=1, max_length=128)]


class UserResponse(BaseModel):
    """A user as the API shows it. Never includes the password hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    display_name: str
    created_at: datetime


class ErrorResponse(BaseModel):
    """The body of every non-validation error."""

    detail: str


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


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


@router.post(
    "/signup",
    response_model=UserResponse,
    status_code=201,
    operation_id="signup",
    responses={409: _error("Email is already registered")},
)
async def signup(
    body: SignupRequest, response: Response, auth: AuthServiceDep, settings: SettingsDep
) -> UserResponse:
    """Create an account and sign it in."""
    user = await auth.signup(
        email=body.email, password=body.password, display_name=body.display_name
    )
    _set_session_cookie(response, auth.issue_token(user), settings)
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=UserResponse,
    status_code=200,
    operation_id="login",
    responses={401: _error("Invalid email or password")},
)
async def login(
    body: LoginRequest, response: Response, auth: AuthServiceDep, settings: SettingsDep
) -> UserResponse:
    """Sign in with email and password."""
    user = await auth.authenticate(email=body.email, password=body.password)
    _set_session_cookie(response, auth.issue_token(user), settings)
    return UserResponse.model_validate(user)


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
