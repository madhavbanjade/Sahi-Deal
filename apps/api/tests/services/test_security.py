"""Password hashing (argon2id) and the session JWT codec.

`sahi_deal.services.security` and `jwt` are imported inside each test so collection
succeeds even before the module and its dependencies exist.
"""

from datetime import UTC, datetime, timedelta
from types import ModuleType
from typing import Any

import pytest

SECRET = "test-secret-for-session-tokens-0123456789abcdef"
OTHER_SECRET = "another-secret-for-session-tokens-9876543210zyx"
ALGORITHM = "HS256"
TTL = timedelta(days=7)
PASSWORD = "correct horse battery staple"


def _security() -> ModuleType:
    import sahi_deal.services.security as security

    return security


def _codec(secret: str = SECRET) -> Any:
    return _security().TokenCodec(secret=secret, algorithm=ALGORITHM, ttl=TTL)


def test_hash_password_is_argon2id_and_not_plaintext() -> None:
    hasher = _security().PasswordHasher()

    password_hash = hasher.hash(PASSWORD)

    assert password_hash.startswith("$argon2id$")
    assert password_hash != PASSWORD
    assert PASSWORD not in password_hash


def test_verify_password_accepts_correct_password() -> None:
    hasher = _security().PasswordHasher()
    password_hash = hasher.hash(PASSWORD)

    assert hasher.verify(password_hash, PASSWORD) is True


def test_verify_password_rejects_wrong_password() -> None:
    hasher = _security().PasswordHasher()
    password_hash = hasher.hash(PASSWORD)

    assert hasher.verify(password_hash, "wrong password") is False


def test_verify_password_returns_false_for_malformed_hash() -> None:
    hasher = _security().PasswordHasher()

    assert hasher.verify("not-an-argon2-hash", PASSWORD) is False


def test_token_round_trip_returns_user_id() -> None:
    codec = _codec()

    token = codec.encode(42)

    assert codec.decode(token) == 42


def test_token_expires_after_seven_days() -> None:
    import jwt

    token = _codec().encode(42)

    # PyJWT's key parameter type names `cryptography` key classes, which Pyright can't
    # resolve because `cryptography` isn't installed (HS256 doesn't need it).
    claims = jwt.decode(token, SECRET, algorithms=[ALGORITHM])  # pyright: ignore[reportUnknownMemberType]
    assert claims["sub"] == "42"
    assert claims["exp"] - claims["iat"] == int(timedelta(days=7).total_seconds())


def test_decode_expired_token_returns_none() -> None:
    codec = _codec()
    token = codec.encode(42, now=datetime.now(UTC) - timedelta(days=8))

    assert codec.decode(token) is None


def test_decode_token_signed_with_other_secret_returns_none() -> None:
    token = _codec(OTHER_SECRET).encode(42)

    assert _codec().decode(token) is None


def test_decode_tampered_token_returns_none() -> None:
    codec = _codec()
    header, payload, signature = codec.encode(42).split(".")
    # Flip one character of the signature so it no longer matches header.payload.
    tampered_char = "A" if signature[0] != "A" else "B"
    tampered = f"{header}.{payload}.{tampered_char}{signature[1:]}"

    assert codec.decode(tampered) is None


def test_decode_token_without_sub_returns_none() -> None:
    import jwt

    now = datetime.now(UTC)
    # See test_token_expires_after_seven_days for why the ignore is needed.
    token = jwt.encode(  # pyright: ignore[reportUnknownMemberType]
        {"iat": now, "exp": now + timedelta(days=1)}, SECRET, algorithm=ALGORITHM
    )

    assert _codec().decode(token) is None


def _b64url(data: bytes) -> str:
    import base64

    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _signed_token(claims: dict[str, Any], *, algorithm: str = ALGORITHM) -> str:
    import jwt

    # See test_token_expires_after_seven_days for why the ignore is needed.
    return jwt.encode(claims, SECRET, algorithm=algorithm)  # pyright: ignore[reportUnknownMemberType]


def _valid_claims(sub: Any = "42") -> dict[str, Any]:
    now = datetime.now(UTC)
    return {"sub": sub, "iat": now, "exp": now + timedelta(days=1)}


def test_decode_unsigned_alg_none_token_returns_none() -> None:
    import json

    exp = int((datetime.now(UTC) + timedelta(days=1)).timestamp())
    header = _b64url(json.dumps({"alg": "none", "typ": "JWT"}).encode())
    payload = _b64url(json.dumps({"sub": "42", "exp": exp}).encode())
    token = f"{header}.{payload}."

    assert _codec().decode(token) is None


# Only the algorithm differs; PyJWT warns that the test secret is short for SHA-512.
@pytest.mark.filterwarnings("ignore::jwt.warnings.InsecureKeyLengthWarning")
def test_decode_token_signed_with_hs512_and_same_secret_returns_none() -> None:
    token = _signed_token(_valid_claims(), algorithm="HS512")

    assert _codec().decode(token) is None


def test_decode_token_without_exp_returns_none() -> None:
    token = _signed_token({"sub": "42", "iat": datetime.now(UTC)})

    assert _codec().decode(token) is None


@pytest.mark.parametrize(
    "sub",
    [
        pytest.param("abc", id="non-numeric"),
        pytest.param("", id="empty"),
        pytest.param("-1", id="negative"),
        pytest.param("0", id="zero"),
        pytest.param("+5", id="plus-sign"),
        pytest.param(" 5", id="leading-space"),
        pytest.param("١٢", id="arabic-indic-digits"),
        pytest.param("²", id="superscript-two"),
        pytest.param(str(2**63), id="bigint-max-plus-one"),
        pytest.param("9" * 20, id="20-digits"),
        pytest.param("1" * 10_000, id="huge"),
    ],
)
def test_decode_token_with_invalid_sub_returns_none(sub: str) -> None:
    token = _signed_token(_valid_claims(sub))

    assert _codec().decode(token) is None


def test_decode_token_with_integer_sub_returns_none() -> None:
    token = _signed_token(_valid_claims(42))

    assert _codec().decode(token) is None


@pytest.mark.parametrize("user_id", [1, 2**63 - 1], ids=["one", "bigint-max"])
def test_decode_token_with_sub_at_range_bounds_returns_user_id(user_id: int) -> None:
    token = _signed_token(_valid_claims(str(user_id)))

    assert _codec().decode(token) == user_id
