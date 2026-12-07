"""Google OpenID Connect: the authorization URL, the code exchange and the ID token's claims."""

import base64
import json
import time
from dataclasses import dataclass
from typing import Any, cast
from urllib.parse import urlencode

import httpx2

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
_ISSUERS = {"https://accounts.google.com", "accounts.google.com"}


class GoogleSignInError(Exception):
    """The sign-in could not be completed; the user is sent back with `signin=failed`."""


@dataclass(frozen=True)
class GoogleProfile:
    sub: str
    email: str
    name: str
    avatar_url: str | None


class GoogleOAuth:
    def __init__(
        self,
        *,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        self._client_id = client_id
        self._client_secret = client_secret
        self._redirect_uri = redirect_uri
        self._transport = transport

    def authorization_url(self, state: str) -> str:
        return (
            AUTH_URL
            + "?"
            + urlencode(
                {
                    "client_id": self._client_id,
                    "redirect_uri": self._redirect_uri,
                    "response_type": "code",
                    "scope": "openid email profile",
                    "state": state,
                    "prompt": "select_account",
                }
            )
        )

    async def profile(self, code: str) -> GoogleProfile:
        """Exchange `code` for an ID token and return its verified profile.

        The token comes straight from Google's token endpoint over TLS, so (as OpenID Connect
        Core 3.1.3.7 allows) its issuer, audience and expiry are checked instead of its signature.
        """
        try:
            async with httpx2.AsyncClient(transport=self._transport, timeout=10) as client:
                response = await client.post(
                    TOKEN_URL,
                    data={
                        "code": code,
                        "client_id": self._client_id,
                        "client_secret": self._client_secret,
                        "redirect_uri": self._redirect_uri,
                        "grant_type": "authorization_code",
                    },
                )
            response.raise_for_status()
            claims = _payload(response.json()["id_token"])
        except (httpx2.HTTPError, KeyError, ValueError) as exc:
            raise GoogleSignInError("token exchange failed") from exc
        if (
            claims.get("iss") not in _ISSUERS
            or claims.get("aud") != self._client_id
            or not isinstance(claims.get("exp"), int)
            or claims["exp"] <= time.time()
            or claims.get("email_verified") is not True
            or not claims.get("sub")
            or not claims.get("email")
        ):
            raise GoogleSignInError("ID token rejected")
        email = str(claims["email"])
        return GoogleProfile(
            sub=str(claims["sub"]),
            email=email,
            name=str(claims.get("name") or email.split("@")[0])[:80],
            avatar_url=claims.get("picture"),
        )


def _payload(id_token: str) -> dict[str, Any]:
    part = id_token.split(".")[1]
    data: object = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
    if not isinstance(data, dict):
        raise ValueError("ID token payload is not an object")
    return cast(dict[str, Any], data)
