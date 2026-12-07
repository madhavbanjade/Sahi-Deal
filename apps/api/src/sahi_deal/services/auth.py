"""Google sign-in and session tokens."""

from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.models import User
from sahi_deal.db.repositories.users import UserRepository
from sahi_deal.services.google import GoogleProfile
from sahi_deal.services.security import TokenCodec


class AuthService:
    """Maps Google profiles and session tokens to users. Never commits."""

    def __init__(self, session: AsyncSession, tokens: TokenCodec) -> None:
        self._users = UserRepository(session)
        self._tokens = tokens

    async def sign_in(self, profile: GoogleProfile) -> User:
        """The user for this Google account, created or updated from its profile."""
        return await self._users.upsert_google(
            sub=profile.sub, email=profile.email, name=profile.name, avatar_url=profile.avatar_url
        )

    def issue_token(self, user: User) -> str:
        """Return a signed session token for `user`."""
        return self._tokens.encode(user.id)

    async def user_from_token(self, token: str | None) -> User | None:
        """The user a session token belongs to, or None if the token is missing, invalid or
        expired, or the user no longer exists."""
        if not token:
            return None
        user_id = self._tokens.decode(token)
        if user_id is None:
            return None
        return await self._users.get_by_id(user_id)
