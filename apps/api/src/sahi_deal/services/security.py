"""Password hashing (argon2id) and the session token codec (signed JWT)."""

from datetime import UTC, datetime, timedelta

import argon2
import jwt
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError


class PasswordHasher:
    """Hashes and verifies passwords with argon2id (argon2-cffi's recommended parameters)."""

    def __init__(self) -> None:
        self._hasher = argon2.PasswordHasher()

    def hash(self, password: str) -> str:
        """Return an encoded argon2id hash (salt and parameters included) of `password`."""
        return self._hasher.hash(password)

    def verify(self, password_hash: str, password: str) -> bool:
        """Return whether `password` matches `password_hash`; a malformed hash is a mismatch."""
        try:
            return self._hasher.verify(password_hash, password)
        except (VerifyMismatchError, InvalidHashError, VerificationError):
            return False

    def needs_rehash(self, password_hash: str) -> bool:
        """Return whether `password_hash` was made with parameters other than the current ones."""
        return self._hasher.check_needs_rehash(password_hash)


# Largest user id (the `users.id` BIGINT column) and its length in decimal digits.
_MAX_USER_ID = 2**63 - 1
_MAX_USER_ID_DIGITS = len(str(_MAX_USER_ID))


class TokenCodec:
    """Encodes a user id into a signed, expiring JWT and decodes it back."""

    def __init__(self, secret: str, algorithm: str, ttl: timedelta) -> None:
        self._secret = secret
        self._algorithm = algorithm
        self._ttl = ttl

    def encode(self, user_id: int, *, now: datetime | None = None) -> str:
        """Return a token for `user_id` issued at `now` (default: the current time)."""
        issued_at = (now or datetime.now(UTC)).replace(microsecond=0)
        claims = {"sub": str(user_id), "iat": issued_at, "exp": issued_at + self._ttl}
        # PyJWT's key parameter type names `cryptography` key classes, which Pyright can't
        # resolve because `cryptography` isn't installed (HS256 doesn't need it).
        return jwt.encode(claims, self._secret, algorithm=self._algorithm)  # pyright: ignore[reportUnknownMemberType]

    def decode(self, token: str) -> int | None:
        """Return the user id in `token`, or None if it is invalid, expired or malformed.

        A `sub` outside 1..2**63-1 is malformed: it can't be a `users.id` (BIGINT), and binding it
        in a query would overflow.
        """
        try:
            claims = jwt.decode(  # pyright: ignore[reportUnknownMemberType] (see `encode`)
                token,
                self._secret,
                algorithms=[self._algorithm],
                options={"require": ["exp", "sub"]},
            )
        except jwt.InvalidTokenError:  # also covers ExpiredSignatureError
            return None
        sub = claims.get("sub")
        if (
            not isinstance(sub, str)
            or len(sub) > _MAX_USER_ID_DIGITS  # checked before int() so huge strings aren't parsed
            or not (sub.isascii() and sub.isdigit())
        ):
            return None
        user_id = int(sub)
        if not 1 <= user_id <= _MAX_USER_ID:
            return None
        return user_id
