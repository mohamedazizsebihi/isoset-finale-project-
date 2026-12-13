"""Unit tests: password hashing, token signing and checking, settings guards."""

import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from pydantic import ValidationError

from app.config import Settings
from app.security import (
    InvalidTokenError,
    create_access_token,
    decode_access_token,
    hash_password,
    needs_rehash,
    verify_password,
)

SECRET = "unit-test-secret-that-is-long-enough-0123456789"
DB_URL = "postgresql+psycopg://user:fake@localhost:5432/fake"


@pytest.fixture
def settings() -> Settings:
    return Settings(database_url=DB_URL, jwt_secret=SECRET)


def forge(payload: dict, key: str = SECRET, algorithm: str = "HS256") -> str:
    return jwt.encode(payload, key, algorithm=algorithm)


def valid_payload(settings: Settings, **changes) -> dict:
    now = datetime.now(UTC)
    payload = {
        "sub": str(uuid.uuid4()),
        "ver": 0,
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "jti": "abc",
    }
    payload.update(changes)
    return payload


def test_password_hash_is_argon2id_and_never_the_password() -> None:
    password_hash = hash_password("correct horse battery")
    assert password_hash.startswith("$argon2id$")
    assert "correct horse battery" not in password_hash
    assert verify_password(password_hash, "correct horse battery")
    assert not verify_password(password_hash, "wrong password!!")
    assert not needs_rehash(password_hash)


def test_verify_password_rejects_a_corrupted_hash() -> None:
    assert not verify_password("not-a-hash", "whatever")


def test_round_trip(settings: Settings) -> None:
    user_id = uuid.uuid4()
    claims = decode_access_token(settings, create_access_token(settings, user_id, 3))
    assert claims.user_id == user_id
    assert claims.token_version == 3


def test_token_lives_at_most_15_minutes(settings: Settings) -> None:
    payload = jwt.decode(
        create_access_token(settings, uuid.uuid4(), 0),
        SECRET,
        algorithms=["HS256"],
        audience=settings.jwt_audience,
    )
    assert payload["exp"] - payload["iat"] <= 15 * 60


@pytest.mark.parametrize(
    "token_factory",
    [
        pytest.param(lambda s: forge(valid_payload(s), key="another-secret-" * 4), id="bad-key"),
        pytest.param(lambda s: forge(valid_payload(s), algorithm="HS512"), id="other-alg"),
        pytest.param(lambda s: jwt.encode(valid_payload(s), None, algorithm="none"), id="alg-none"),
        pytest.param(
            lambda s: forge(valid_payload(s, exp=datetime.now(UTC) - timedelta(seconds=1))),
            id="expired",
        ),
        pytest.param(lambda s: forge(valid_payload(s, aud="someone-else")), id="audience"),
        pytest.param(lambda s: forge(valid_payload(s, iss="someone-else")), id="issuer"),
        pytest.param(lambda s: forge(valid_payload(s, sub="not-a-uuid")), id="bad-subject"),
        pytest.param(lambda s: forge(valid_payload(s, ver="0")), id="version-string"),
        pytest.param(lambda s: forge(valid_payload(s, ver=True)), id="version-bool"),
        pytest.param(
            lambda s: forge({k: v for k, v in valid_payload(s).items() if k != "ver"}),
            id="no-version",
        ),
        pytest.param(lambda s: "not.a.token", id="garbage"),
    ],
)
def test_forged_or_invalid_tokens_are_rejected(settings: Settings, token_factory) -> None:
    with pytest.raises(InvalidTokenError):
        decode_access_token(settings, token_factory(settings))


def test_tampered_payload_is_rejected(settings: Settings) -> None:
    header, _, signature = create_access_token(settings, uuid.uuid4(), 0).split(".")
    other_payload = forge(valid_payload(settings, ver=99)).split(".")[1]
    with pytest.raises(InvalidTokenError):
        decode_access_token(settings, f"{header}.{other_payload}.{signature}")


def test_settings_refuse_long_lived_tokens() -> None:
    with pytest.raises(ValidationError):
        Settings(database_url=DB_URL, jwt_secret=SECRET, access_token_ttl_seconds=901)


def test_settings_refuse_a_short_secret() -> None:
    with pytest.raises(ValidationError):
        Settings(database_url=DB_URL, jwt_secret="too-short")


def test_settings_never_print_secrets() -> None:
    settings = Settings(database_url=DB_URL, jwt_secret=SECRET)
    assert SECRET not in repr(settings)
    assert "fake@" not in repr(settings)
