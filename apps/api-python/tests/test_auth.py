"""API tests of APP-001 on a real PostgreSQL: nominal and error cases."""

import logging

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, inspect, select
from sqlalchemy.orm import Session, sessionmaker

from app import auth as auth_module
from app.auth import AuthService
from app.config import Settings
from app.db import User
from app.events import Event, EventType, LoggingEventPublisher
from tests.conftest import FakeClock, RecordingPublisher, alembic_config

EMAIL = "alice@example.com"
PASSWORD = "correct horse battery staple"


def register(client: TestClient, email: str = EMAIL, password: str = PASSWORD):
    return client.post("/auth/register", json={"email": email, "password": password})


def login(client: TestClient, email: str = EMAIL, password: str = PASSWORD):
    return client.post("/auth/login", json={"email": email, "password": password})


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def token_for(client: TestClient) -> str:
    response = login(client)
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


# --- Register and login ------------------------------------------------------


def test_register_then_login_then_me(client: TestClient, publisher: RecordingPublisher) -> None:
    response = register(client)
    assert response.status_code == 202
    assert PASSWORD not in response.text

    response = login(client)
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert 0 < body["expires_in"] <= 900
    assert response.headers["Cache-Control"] == "no-store"

    me = client.get("/auth/me", headers=bearer(body["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == EMAIL
    assert "password" not in me.text
    assert publisher.types == ["LoginSucceeded"]


def test_email_is_normalised(client: TestClient) -> None:
    register(client, email="  Alice@Example.COM ")
    assert login(client, email="alice@example.com").status_code == 200


def test_registering_an_existing_address_changes_nothing(client: TestClient) -> None:
    first = register(client)
    second = register(client, password="Another-Password-0000")
    assert (second.status_code, second.json()) == (first.status_code, first.json())
    assert login(client).status_code == 200
    assert login(client, password="Another-Password-0000").status_code == 401


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"email": EMAIL, "password": "Shrt-pw1"}, id="short-password"),
        pytest.param({"email": EMAIL, "password": "x" * 129}, id="long-password"),
        pytest.param({"email": "not-an-email", "password": PASSWORD}, id="bad-email"),
        pytest.param({"email": EMAIL, "password": PASSWORD, "role": "admin"}, id="extra-field"),
        pytest.param({"email": EMAIL}, id="missing-password"),
    ],
)
def test_invalid_registration_is_refused_without_echoing_input(
    client: TestClient, payload: dict
) -> None:
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 422
    assert all("input" not in error for error in response.json()["detail"])
    assert "Shrt-pw1" not in response.text
    assert "x" * 129 not in response.text


def test_login_does_not_tell_whether_an_email_exists(client: TestClient) -> None:
    register(client)
    wrong_password = login(client, password="Wrong-Password-0000")
    unknown_email = login(client, email="nobody@example.com", password="Wrong-Password-0000")
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json() == {"detail": "Invalid credentials"}
    assert wrong_password.headers["WWW-Authenticate"] == unknown_email.headers["WWW-Authenticate"]


def test_passwords_never_appear_in_logs_or_events(
    client: TestClient, publisher: RecordingPublisher, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    register(client)
    login(client, password="Wrong-Password-0000")
    login(client)
    assert PASSWORD not in caplog.text
    assert "Wrong-Password-0000" not in caplog.text
    assert publisher.types == ["LoginFailed", "LoginSucceeded"]
    assert all(EMAIL not in str(event.to_payload()) for event in publisher.events)


def test_password_hash_is_stored_not_the_password(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    register(client)
    with session_factory() as session:
        stored = session.scalars(select(User.password_hash)).one()
    assert stored.startswith("$argon2id$")
    assert PASSWORD not in stored


# --- Progressive slowdown (credential stuffing, constat 1) ---------------------


@pytest.mark.parametrize("known_account", [True, False], ids=["known", "unknown"])
def test_login_is_slowed_down_after_five_failures(
    client: TestClient, clock: FakeClock, publisher: RecordingPublisher, known_account: bool
) -> None:
    if known_account:
        register(client)
    for _ in range(5):
        assert login(client, password="Wrong-Password-0000").status_code == 401

    blocked = login(client)  # even the right password waits
    assert blocked.status_code == 429
    assert blocked.headers["Retry-After"] == "1"
    assert publisher.types[-1] == "LoginFailed"

    clock.advance(1)
    assert login(client, password="Wrong-Password-0000").status_code == 401
    assert login(client).headers["Retry-After"] == "2"  # the delay doubles


def test_delay_is_capped(client: TestClient, clock: FakeClock, settings: Settings) -> None:
    for _ in range(20):
        login(client, password="Wrong-Password-0000")
        clock.advance(settings.throttle_max_delay_seconds)
    login(client, password="Wrong-Password-0000")
    response = login(client)
    assert int(response.headers["Retry-After"]) <= settings.throttle_max_delay_seconds


def test_success_resets_the_email_counter(client: TestClient) -> None:
    register(client)
    for _ in range(4):
        login(client, password="Wrong-Password-0000")
    assert login(client).status_code == 200
    for _ in range(4):
        assert login(client, password="Wrong-Password-0000").status_code == 401


def test_old_failures_are_forgotten(client: TestClient, clock: FakeClock) -> None:
    for _ in range(4):
        login(client, password="Wrong-Password-0000")
    clock.advance(3601)
    assert login(client, password="Wrong-Password-0000").status_code == 401
    assert login(client, password="Wrong-Password-0000").status_code == 401


def test_one_ip_trying_many_accounts_is_slowed_down(client: TestClient) -> None:
    for index in range(20):
        login(client, email=f"victim{index}@example.com", password="Wrong-Password-0000")
    assert login(client, email="fresh@example.com").status_code == 429


# --- Tokens and revocation ---------------------------------------------------


@pytest.mark.parametrize(
    "headers",
    [
        pytest.param({}, id="no-token"),
        pytest.param({"Authorization": "Bearer not.a.token"}, id="garbage"),
        pytest.param({"Authorization": "Basic YWxpY2U6cHdk"}, id="other-scheme"),
    ],
)
def test_protected_route_requires_a_valid_token(client: TestClient, headers: dict) -> None:
    response = client.get("/auth/me", headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_logout_revokes_the_token(client: TestClient) -> None:
    register(client)
    token = token_for(client)
    assert client.post("/auth/logout", headers=bearer(token)).status_code == 204
    assert client.get("/auth/me", headers=bearer(token)).status_code == 401
    assert client.post("/auth/logout", headers=bearer(token)).status_code == 401
    assert client.get("/auth/me", headers=bearer(token_for(client))).status_code == 200


def test_logout_revokes_every_token_of_the_user(client: TestClient) -> None:
    register(client)
    first, second = token_for(client), token_for(client)
    client.post("/auth/logout", headers=bearer(first))
    assert client.get("/auth/me", headers=bearer(second)).status_code == 401


def test_revocation_does_not_depend_on_redis(down_redis_client: TestClient) -> None:
    # Revocation is the token_version column (ADR-21): the authentication code never
    # touches Redis, which only caches the public catalogue (APP-008). So revocation holds
    # when Redis is stopped, evicts keys or is not deployed.
    used = {
        getattr(item, "__module__", None) or getattr(item, "__name__", "")
        for item in vars(auth_module).values()
    }
    assert not any(name.startswith(("redis", "app.cache")) for name in used)
    test_logout_revokes_the_token(down_redis_client)


def test_token_of_a_deleted_user_is_rejected(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    register(client)
    token = token_for(client)
    with session_factory() as session:
        session.execute(delete(User))
        session.commit()
    assert client.get("/auth/me", headers=bearer(token)).status_code == 401


def test_change_password_revokes_tokens(
    client: TestClient,
    session_factory: sessionmaker[Session],
    settings: Settings,
    publisher: RecordingPublisher,
) -> None:
    register(client)
    token = token_for(client)
    with session_factory() as session:
        service = AuthService(session, settings, publisher)
        user = session.scalars(select(User)).one()
        assert not service.change_password(user, "Wrong-Password-0000", "New-Password-0000")
        assert not service.change_password(user, PASSWORD, "short")
        assert service.change_password(user, PASSWORD, "New-Password-0000")
    assert client.get("/auth/me", headers=bearer(token)).status_code == 401
    assert login(client).status_code == 401
    assert login(client, password="New-Password-0000").status_code == 200


# --- Events and schema -------------------------------------------------------


def test_logging_publisher_writes_one_json_line(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="secureshop.events")
    LoggingEventPublisher().publish(Event(EventType.LOGIN_FAILED))
    assert '"type": "LoginFailed"' in caplog.text
    assert '"occurred_at": "' in caplog.text


def test_migrations_downgrade_and_upgrade(engine: Engine) -> None:
    with engine.begin() as connection:
        command.downgrade(alembic_config(connection), "base")
        assert not {"users", "login_throttle"} & set(inspect(connection).get_table_names())
        command.upgrade(alembic_config(connection), "head")
        assert {"users", "login_throttle"} <= set(inspect(connection).get_table_names())
