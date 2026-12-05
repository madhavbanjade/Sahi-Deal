"""UserRepository: create and look up users against the real test DB.

`sahi_deal.db.repositories.users` and `sahi_deal.db.errors` are imported inside each test so
the file collects before those modules exist and each test fails on its own.
"""

from datetime import datetime
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import User

HASH = "$argon2id$v=19$m=65536,t=3,p=4$c29tZXNhbHQ$fakehashfortests"
OTHER_HASH = "$argon2id$v=19$m=65536,t=3,p=4$b3RoZXJzYWx0$anotherfakehash"


def _repo(db: AsyncSession) -> Any:
    from sahi_deal.db.repositories.users import UserRepository

    return UserRepository(db)


async def test_create_user_returns_user_with_id_and_created_at(db: AsyncSession) -> None:
    user = await _repo(db).create(email="asha@example.com", password_hash=HASH, display_name="Asha")

    assert isinstance(user, User)
    assert isinstance(user.id, int)
    assert isinstance(user.created_at, datetime)
    assert user.email == "asha@example.com"
    assert user.display_name == "Asha"
    assert user.password_hash == HASH


async def test_get_by_email_is_case_insensitive(db: AsyncSession) -> None:
    repo = _repo(db)
    created = await repo.create(
        email="Mixed.Case@Example.com", password_hash=HASH, display_name="Mixed"
    )

    found = await repo.get_by_email("mixed.case@EXAMPLE.COM")

    assert found is not None
    assert found.id == created.id


async def test_get_by_email_unknown_returns_none(db: AsyncSession) -> None:
    repo = _repo(db)
    await repo.create(email="known@example.com", password_hash=HASH, display_name="Known")

    assert await repo.get_by_email("unknown@example.com") is None


async def test_get_by_id_unknown_returns_none(db: AsyncSession) -> None:
    repo = _repo(db)
    user = await repo.create(email="someone@example.com", password_hash=HASH, display_name="Some")

    assert await repo.get_by_id(user.id + 1_000_000) is None


async def test_create_duplicate_email_raises_unique_violation(db: AsyncSession) -> None:
    from sahi_deal.db.errors import UniqueViolationError

    repo = _repo(db)
    await repo.create(email="dup@example.com", password_hash=HASH, display_name="First")

    with pytest.raises(UniqueViolationError) as exc_info:
        await repo.create(email="DUP@example.com", password_hash=OTHER_HASH, display_name="Second")

    assert exc_info.value.constraint == "uq_users_email"


async def test_create_duplicate_email_leaves_session_usable(db: AsyncSession) -> None:
    from sahi_deal.db.errors import UniqueViolationError

    repo = _repo(db)
    first = await repo.create(email="taken@example.com", password_hash=HASH, display_name="First")

    with pytest.raises(UniqueViolationError):
        await repo.create(email="taken@example.com", password_hash=OTHER_HASH, display_name="Dup")

    # The failed insert is rolled back to its savepoint: earlier work survives, new work succeeds.
    found = await repo.get_by_email("taken@example.com")
    assert found is not None
    assert found.id == first.id
    other = await repo.create(email="free@example.com", password_hash=HASH, display_name="Free")
    assert other.id != first.id
    assert await repo.get_by_id(other.id) is not None


async def test_update_password_hash_persists(db: AsyncSession) -> None:
    repo = _repo(db)
    user = await repo.create(email="rehash@example.com", password_hash=HASH, display_name="Re")

    await repo.update_password_hash(user, OTHER_HASH)

    stored = await db.scalar(select(User.password_hash).where(User.id == user.id))
    assert stored == OTHER_HASH
