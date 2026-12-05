"""Queries on `users`."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.errors import UniqueViolationError
from sahi_deal.db.models import User

# Name of the unique constraint on `users.email`, as reported in `UniqueViolationError.constraint`.
EMAIL_UNIQUE_CONSTRAINT = "uq_users_email"
_UNIQUE_VIOLATION_SQLSTATE = "23505"


def _unique_constraint_name(exc: IntegrityError) -> str | None:
    """The constraint name if `exc` is a unique violation, else None.

    SQLAlchemy wraps asyncpg's error; the original (with `sqlstate` and `constraint_name`) is the
    adapted DBAPI error's `__cause__`.
    """
    cause = exc.orig.__cause__ if exc.orig is not None else None
    if getattr(cause, "sqlstate", None) != _UNIQUE_VIOLATION_SQLSTATE:
        return None
    name = getattr(cause, "constraint_name", None)
    return name if isinstance(name, str) else None


class UserRepository:
    """Create and look up users. Never commits: the caller owns the transaction."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: int) -> User | None:
        return await self._session.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        """Case-insensitive: `email` is citext."""
        return await self._session.scalar(select(User).where(User.email == email))

    async def create(self, *, email: str, password_hash: str, display_name: str) -> User:
        """Insert a user and return it with `id` and `created_at` loaded.

        The insert runs in a savepoint, so a duplicate email rolls back only this insert and the
        caller's transaction stays usable.

        Raises:
            UniqueViolationError: `email` is already taken (constraint `uq_users_email`).
        """
        user = User(email=email, password_hash=password_hash, display_name=display_name)
        try:
            async with self._session.begin_nested():
                self._session.add(user)
                await self._session.flush()
        except IntegrityError as exc:
            if _unique_constraint_name(exc) == EMAIL_UNIQUE_CONSTRAINT:
                raise UniqueViolationError(EMAIL_UNIQUE_CONSTRAINT) from exc
            raise
        await self._session.refresh(user)
        return user

    async def update_password_hash(self, user: User, password_hash: str) -> None:
        """Store a new hash for `user` (e.g. after an argon2 parameter upgrade)."""
        user.password_hash = password_hash
        await self._session.flush()
