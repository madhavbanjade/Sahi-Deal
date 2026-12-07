"""UserRepository against the real test DB: Google users are found by `sub`, then by email."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import User
from sahi_deal.db.repositories.users import UserRepository


async def _upsert(db: AsyncSession, **kw: str | None) -> User:
    claims = {
        "sub": "g-1",
        "email": "asha@gmail.com",
        "name": "Asha",
        "avatar_url": "https://lh3.googleusercontent.com/a",
    } | kw
    return await UserRepository(db).upsert_google(**claims)  # type: ignore[arg-type]


async def test_upsert_google_creates_a_user(db: AsyncSession) -> None:
    user = await _upsert(db)

    assert user.id is not None and user.created_at is not None
    assert (user.google_sub, user.email, user.display_name) == ("g-1", "asha@gmail.com", "Asha")


async def test_upsert_google_updates_the_user_with_the_same_sub(db: AsyncSession) -> None:
    first = await _upsert(db)

    again = await _upsert(db, email="new@gmail.com", name="Asha R.", avatar_url=None)

    assert again.id == first.id
    assert (again.email, again.display_name, again.avatar_url) == ("new@gmail.com", "Asha R.", None)


async def test_upsert_google_links_an_account_with_the_same_email(db: AsyncSession) -> None:
    db.add(User(email="Asha@Gmail.com", display_name="Old", google_sub=None))
    await db.flush()

    user = await _upsert(db)

    assert len(list(await db.scalars(select(User)))) == 1
    assert user.google_sub == "g-1" and user.display_name == "Asha"


async def test_get_by_id_unknown_returns_none(db: AsyncSession) -> None:
    assert await UserRepository(db).get_by_id(987654321) is None
