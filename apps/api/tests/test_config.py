"""Settings validation for the session secret.

Each test builds `Settings` through `_settings`, which passes `_env_file=None` and explicit
kwargs, so the developer's `apps/api/.env` can't change the outcome (init kwargs also win
over environment variables).
"""

from typing import Any

import pytest
from pydantic import ValidationError

from sahi_deal.config import Settings

DEV_DEFAULT_SECRET = "dev-only-insecure-secret-change-me-0123456789"


def _settings(**overrides: Any) -> Settings:
    # `_env_file` is a pydantic-settings init option, not a field, so the type checker doesn't
    # know it; passing it through the mapping keeps the call type-clean.
    options: dict[str, Any] = {"_env_file": None, **overrides}
    return Settings(**options)


def test_jwt_secret_shorter_than_32_chars_is_rejected() -> None:
    # A 32-character secret is accepted: the field exists and the boundary is inclusive.
    accepted = _settings(jwt_secret="x" * 32)
    assert accepted.jwt_secret.get_secret_value() == "x" * 32

    with pytest.raises(ValidationError, match="jwt_secret"):
        _settings(jwt_secret="x" * 31)


def test_default_secret_rejected_when_cookie_secure() -> None:
    # The dev default is fine on plain-HTTP local dev...
    _settings(jwt_secret=DEV_DEFAULT_SECRET, cookie_secure=False)

    # ...but a secure (production) deployment must set its own secret.
    with pytest.raises(ValidationError):
        _settings(jwt_secret=DEV_DEFAULT_SECRET, cookie_secure=True)
