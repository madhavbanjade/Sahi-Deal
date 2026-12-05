"""Signup, password checks and session tokens."""

import secrets

import anyio.to_thread
from anyio import CapacityLimiter
from sqlalchemy.ext.asyncio import AsyncSession

from sahi_deal.db.errors import UniqueViolationError
from sahi_deal.db.models import User
from sahi_deal.db.repositories.users import EMAIL_UNIQUE_CONSTRAINT, UserRepository
from sahi_deal.services.errors import EmailTakenError, InvalidCredentialsError
from sahi_deal.services.security import PasswordHasher, TokenCodec

# argon2 hashing and verifying is CPU-bound (and uses 64 MiB per call), so it runs in worker
# threads (argon2-cffi releases the GIL) instead of blocking the event loop. At most this many run
# at once, which caps the memory argon2 can take.
_ARGON2_LIMITER = CapacityLimiter(4)

# Verified against when the email is unknown, so a login for a missing account costs the same
# argon2 work as a wrong password and response timing doesn't reveal which emails exist.
# Hashed with the current parameters at import, so it stays in step with real hashes.
_DUMMY_PASSWORD_HASH = PasswordHasher().hash(secrets.token_urlsafe(32))


class AuthService:
    """Creates accounts, checks credentials and maps session tokens to users.

    Never commits: the request's session owns the transaction.
    """

    def __init__(self, session: AsyncSession, hasher: PasswordHasher, tokens: TokenCodec) -> None:
        self._users = UserRepository(session)
        self._hasher = hasher
        self._tokens = tokens

    async def signup(self, *, email: str, password: str, display_name: str) -> User:
        """Create a user with an argon2 hash of `password`.

        Raises:
            EmailTakenError: an account with this email (in any case) already exists.
        """
        email = email.strip()
        if await self._users.get_by_email(email) is not None:
            raise EmailTakenError
        password_hash = await self._hash(password)
        try:
            return await self._users.create(
                email=email,
                password_hash=password_hash,
                display_name=display_name,
            )
        except UniqueViolationError as exc:
            # Another signup with the same email committed between the check and the insert.
            if exc.constraint == EMAIL_UNIQUE_CONSTRAINT:
                raise EmailTakenError from exc
            raise

    async def authenticate(self, *, email: str, password: str) -> User:
        """Return the user whose email and password match.

        Upgrades the stored hash when it was made with outdated argon2 parameters.

        Raises:
            InvalidCredentialsError: unknown email or wrong password (never says which).
        """
        user = await self._users.get_by_email(email.strip())
        if user is None:
            await self._verify(_DUMMY_PASSWORD_HASH, password)
            raise InvalidCredentialsError
        if not await self._verify(user.password_hash, password):
            raise InvalidCredentialsError
        if self._hasher.needs_rehash(user.password_hash):
            await self._users.update_password_hash(user, await self._hash(password))
        return user

    async def _hash(self, password: str) -> str:
        """`PasswordHasher.hash` in a worker thread (see `_ARGON2_LIMITER`)."""
        return await anyio.to_thread.run_sync(self._hasher.hash, password, limiter=_ARGON2_LIMITER)

    async def _verify(self, password_hash: str, password: str) -> bool:
        """`PasswordHasher.verify` in a worker thread (see `_ARGON2_LIMITER`)."""
        return await anyio.to_thread.run_sync(
            self._hasher.verify, password_hash, password, limiter=_ARGON2_LIMITER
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
