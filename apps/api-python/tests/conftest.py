"""Test fixtures: a real PostgreSQL, migrated with Alembic, and the API with overrides.

The database comes from TEST_DATABASE_URL when set (CI service container), otherwise
from a throwaway container started with testcontainers (Docker required).
"""

import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.auth import get_clock
from app.config import Settings, get_settings
from app.db import get_session
from app.events import Event, get_event_publisher
from app.main import create_app
from app.metrics import ping_database

POSTGRES_IMAGE = "postgres:18.7-alpine3.25"
# Test-only signing key: fake, never used outside the test suite.
TEST_JWT_SECRET = "test-only-jwt-secret-not-used-anywhere-0123456789"
API_DIR = Path(__file__).resolve().parents[1]
# Nothing listens on port 1: the connection is refused at once, like a database that is down.
UNREACHABLE_DATABASE_URL = "postgresql+psycopg://postgres@127.0.0.1:1/postgres"


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    url = os.environ.get("TEST_DATABASE_URL")
    if url:
        yield url
        return
    from testcontainers.community.postgres import PostgresContainer

    with PostgresContainer(POSTGRES_IMAGE, driver="psycopg") as postgres:
        yield postgres.get_connection_url()


def alembic_config(connection) -> Config:
    config = Config(str(API_DIR / "alembic.ini"))
    config.attributes["connection"] = connection
    return config


@pytest.fixture(scope="session")
def engine(database_url: str) -> Iterator[Engine]:
    engine = create_engine(database_url)
    with engine.begin() as connection:
        command.upgrade(alembic_config(connection), "head")
    yield engine
    engine.dispose()


@pytest.fixture
def settings(database_url: str) -> Settings:
    return make_settings(database_url)


def make_settings(database_url: str) -> Settings:
    # Metrics on the loopback and a free port: tests never collide on port 9000.
    return Settings(
        database_url=database_url,
        jwt_secret=TEST_JWT_SECRET,
        metrics_host="127.0.0.1",
        metrics_port=0,
    )


@pytest.fixture
def session_factory(engine: Engine) -> Iterator[sessionmaker[Session]]:
    yield sessionmaker(bind=engine, expire_on_commit=False)
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE order_items, orders, products, users, login_throttle"))


class FakeClock:
    def __init__(self) -> None:
        self.now = datetime(2026, 12, 13, 10, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)


class RecordingPublisher:
    def __init__(self) -> None:
        self.events: list[Event] = []

    def publish(self, event: Event) -> None:
        self.events.append(event)

    @property
    def types(self) -> list[str]:
        return [event.type.value for event in self.events]


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def publisher() -> RecordingPublisher:
    return RecordingPublisher()


def configure_app(
    app: FastAPI,
    settings: Settings,
    session_factory: sessionmaker[Session],
    clock: FakeClock,
    publisher: RecordingPublisher,
) -> FastAPI:
    def session_override() -> Iterator[Session]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_session] = session_override
    app.dependency_overrides[get_clock] = lambda: clock
    app.dependency_overrides[get_event_publisher] = lambda: publisher
    return app


@contextmanager
def running_client(app: FastAPI, **kwargs: bool) -> Iterator[TestClient]:
    """A client with the lifespan run: metrics server started, /readyz ready."""
    with TestClient(app, **kwargs) as test_client:
        yield test_client


@pytest.fixture
def client(
    engine: Engine,
    settings: Settings,
    session_factory: sessionmaker[Session],
    clock: FakeClock,
    publisher: RecordingPublisher,
) -> Iterator[TestClient]:
    app = create_app(db_ping=lambda: ping_database(engine))
    with running_client(configure_app(app, settings, session_factory, clock, publisher)) as c:
        yield c


@pytest.fixture
def down_engine() -> Iterator[Engine]:
    engine = create_engine(UNREACHABLE_DATABASE_URL, connect_args={"connect_timeout": 2})
    yield engine
    engine.dispose()


@pytest.fixture
def down_client(
    down_engine: Engine, clock: FakeClock, publisher: RecordingPublisher
) -> Iterator[TestClient]:
    """The API while PostgreSQL is down: every query fails, the probe ping included."""
    app = create_app(db_ping=lambda: ping_database(down_engine))
    configure_app(
        app,
        make_settings(UNREACHABLE_DATABASE_URL),
        sessionmaker(bind=down_engine, expire_on_commit=False),
        clock,
        publisher,
    )
    with running_client(app) as c:
        yield c


def _scrape(test_client: TestClient) -> str:
    """Read /metrics the way Prometheus does: over HTTP, on the metrics port."""
    port = test_client.app.state.metrics_server.server_port  # type: ignore[attr-defined]
    response = httpx.get(f"http://127.0.0.1:{port}/metrics", timeout=10)
    response.raise_for_status()
    return response.text


@pytest.fixture
def scrape() -> Callable[[TestClient], str]:
    return _scrape
