"""Queries on `users`."""

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import User


class UserRepository:
    """Look up and upsert users. Never commits: the caller owns the transaction."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: int) -> User | None:
        return await self._session.get(User, user_id)

    async def upsert_google(
        self, *, sub: str, email: str, name: str, avatar_url: str | None
    ) -> User:
        """The user with this Google `sub`, else the one with this (verified) email, else a new
        one; its email, name and avatar are set from Google either way."""
        user = await self._session.scalar(
            select(User)
            .where(or_(User.google_sub == sub, User.email == email))
            .order_by((User.google_sub == sub).desc())
            .limit(1)
            .with_for_update()
        )
        if user is None:
            user = User(email=email)
            self._session.add(user)
        user.google_sub, user.email, user.display_name, user.avatar_url = (
            sub,
            email,
            name,
            avatar_url,
        )
        await self._session.flush()
        await self._session.refresh(user)
        return user
