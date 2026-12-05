"""AuthService: signup, password checks and resolving a session token to a user.

`sahi_deal.services.auth` is imported inside each test so the file collects before the
module exists and each test fails on its own.
"""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import User
from sahi_deal.services.errors import EmailTakenError, InvalidCredentialsError
from sahi_deal.services.security import PasswordHasher, TokenCodec

PASSWORD = "s3cret-pass-word"

UserFactory = Callable[..., Awaitable[User]]


def _service(db: AsyncSession, tokens: TokenCodec) -> Any:
    from sahi_deal.services.auth import AuthService

    return AuthService(db, PasswordHasher(), tokens)


async def test_signup_stores_argon2_hash_not_password(
    db: AsyncSession, token_codec: TokenCodec
) -> None:
    user = await _service(db, token_codec).signup(
        email="new@example.com", password=PASSWORD, display_name="New"
    )

    assert isinstance(user, User)
    assert user.id is not None
    assert user.password_hash != PASSWORD
    assert PASSWORD not in user.password_hash
    assert user.password_hash.startswith("$argon2id$")
    assert PasswordHasher().verify(user.password_hash, PASSWORD)


async def test_signup_duplicate_email_raises_email_taken(
    db: AsyncSession, token_codec: TokenCodec
) -> None:
    service = _service(db, token_codec)
    await service.signup(email="twice@example.com", password=PASSWORD, display_name="One")

    with pytest.raises(EmailTakenError):
        await service.signup(email="twice@example.com", password=PASSWORD, display_name="Two")


async def test_signup_duplicate_email_different_case_raises_email_taken(
    db: AsyncSession, token_codec: TokenCodec
) -> None:
    service = _service(db, token_codec)
    await service.signup(email="case@example.com", password=PASSWORD, display_name="One")

    with pytest.raises(EmailTakenError):
        await service.signup(email="CASE@Example.COM", password=PASSWORD, display_name="Two")


async def test_authenticate_wrong_password_raises_invalid_credentials(
    db: AsyncSession, token_codec: TokenCodec, user_factory: UserFactory
) -> None:
    user = await user_factory(password=PASSWORD)

    with pytest.raises(InvalidCredentialsError):
        await _service(db, token_codec).authenticate(email=user.email, password="wrong-password")


async def test_authenticate_unknown_email_raises_invalid_credentials(
    db: AsyncSession, token_codec: TokenCodec
) -> None:
    with pytest.raises(InvalidCredentialsError):
        await _service(db, token_codec).authenticate(email="nobody@example.com", password=PASSWORD)


async def test_user_from_token_for_deleted_user_returns_none(
    db: AsyncSession, token_codec: TokenCodec, user_factory: UserFactory
) -> None:
    user = await user_factory()
    token = token_codec.encode(user.id)
    await db.delete(user)
    await db.flush()

    assert await _service(db, token_codec).user_from_token(token) is None


async def test_user_from_expired_token_returns_none(
    db: AsyncSession, token_codec: TokenCodec, user_factory: UserFactory
) -> None:
    user = await user_factory()
    expired = token_codec.encode(user.id, now=datetime.now(UTC) - timedelta(days=8))

    assert await _service(db, token_codec).user_from_token(expired) is None


async def test_authenticate_rehashes_outdated_hash_and_stores_it(
    db: AsyncSession, token_codec: TokenCodec
) -> None:
    import argon2

    from sahi_deal.db.repositories.users import UserRepository

    weak_hash = argon2.PasswordHasher(time_cost=1, memory_cost=8192, parallelism=1).hash(PASSWORD)
    hasher = PasswordHasher()
    assert hasher.needs_rehash(weak_hash)  # precondition: the parameters really are outdated
    user = await UserRepository(db).create(
        email="weak@example.com", password_hash=weak_hash, display_name="Weak"
    )

    await _service(db, token_codec).authenticate(email="weak@example.com", password=PASSWORD)

    stored = await db.scalar(select(User.password_hash).where(User.id == user.id))
    assert stored is not None
    assert stored != weak_hash
    assert hasher.needs_rehash(stored) is False
    assert hasher.verify(stored, PASSWORD)


async def test_authenticate_current_hash_is_not_rewritten(
    db: AsyncSession, token_codec: TokenCodec, user_factory: UserFactory
) -> None:
    user = await user_factory(password=PASSWORD)
    original = user.password_hash

    await _service(db, token_codec).authenticate(email=user.email, password=PASSWORD)

    stored = await db.scalar(select(User.password_hash).where(User.id == user.id))
    assert stored == original


async def test_signup_email_taken_between_check_and_insert_raises_email_taken(
    db: AsyncSession,
    token_codec: TokenCodec,
    user_factory: UserFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from sahi_deal.db.repositories.users import UserRepository

    await user_factory(email="race@example.com")

    # Simulate a concurrent signup committing after the pre-check: the check sees no user,
    # so only the unique constraint on insert can catch the duplicate.
    async def get_by_email_misses(self: UserRepository, email: str) -> User | None:
        return None

    monkeypatch.setattr(UserRepository, "get_by_email", get_by_email_misses)

    with pytest.raises(EmailTakenError):
        await _service(db, token_codec).signup(
            email="RACE@example.com", password=PASSWORD, display_name="Second"
        )

    # The failed insert rolled back only its savepoint; the session is still usable.
    count = await db.scalar(
        select(func.count()).select_from(User).where(User.email == "race@example.com")
    )
    assert count == 1
