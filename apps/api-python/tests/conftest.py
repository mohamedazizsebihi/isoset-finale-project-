"""Test fixtures: a real PostgreSQL, migrated with Alembic, a real Redis, the collector,
and the API.

The database comes from TEST_DATABASE_URL when set (CI service container), otherwise
from a throwaway container started with testcontainers (Docker required). Redis likewise
comes from TEST_REDIS_URL or from a container, started only by the tests that use it. The
collector comes from TEST_COLLECTOR_URL (started by the CI job) or is built from
apps/collector-go/Dockerfile: the real binary, not an imitation (APP-005, decision D7).
"""

import os
import time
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
from redis import Redis
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.auth import get_clock
from app.config import Settings, get_settings
from app.db import get_session
from app.events import Event, get_event_publisher
from app.main import create_app
from app.metrics import ping_database

POSTGRES_IMAGE = "postgres:18.7-alpine3.25"
REDIS_IMAGE = "redis:8.12.2-alpine3.23"
# Test-only signing key: fake, never used outside the test suite.
TEST_JWT_SECRET = "test-only-jwt-secret-not-used-anywhere-0123456789"
API_DIR = Path(__file__).resolve().parents[1]
COLLECTOR_DIR = API_DIR.parent / "collector-go"
COLLECTOR_PORT = 8081
# Nothing listens on port 1: the connection is refused at once, like a database that is down.
UNREACHABLE_DATABASE_URL = "postgresql+psycopg://postgres@127.0.0.1:1/postgres"
# Same for Redis: every command is refused at once, like a Redis that is down.
UNREACHABLE_REDIS_URL = "redis://127.0.0.1:1/0"
# Same for the collector: every event is refused at once, like a collector that is down.
UNREACHABLE_COLLECTOR_URL = "http://127.0.0.1:1"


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


def make_settings(database_url: str, **overrides: object) -> Settings:
    # Metrics on the loopback and a free port: tests never collide on port 9000.
    values: dict[str, object] = {
        "database_url": database_url,
        "jwt_secret": TEST_JWT_SECRET,
        "metrics_host": "127.0.0.1",
        "metrics_port": 0,
    }
    return Settings(**(values | overrides))  # type: ignore[arg-type]


@pytest.fixture(scope="session")
def redis_url() -> Iterator[str]:
    url = os.environ.get("TEST_REDIS_URL")
    if url:
        yield url
        return
    from testcontainers.community.redis import RedisContainer

    with RedisContainer(REDIS_IMAGE) as container:
        host = container.get_container_host_ip()
        yield f"redis://{host}:{container.get_exposed_port(6379)}/0"


def wait_for(condition: Callable[[], bool], timeout: float = 30.0) -> None:
    """Poll until ``condition()`` holds: events and containers are asynchronous."""
    deadline = time.monotonic() + timeout
    while not condition():
        if time.monotonic() > deadline:
            raise AssertionError(f"condition not met within {timeout} s")
        time.sleep(0.05)


def _collector_healthy(url: str) -> bool:
    try:
        return httpx.get(f"{url}/healthz", timeout=1).status_code == 200
    except httpx.HTTPError:
        return False


@pytest.fixture(scope="session")
def collector_url() -> Iterator[str]:
    url = os.environ.get("TEST_COLLECTOR_URL")
    if url:
        wait_for(lambda: _collector_healthy(url))
        yield url
        return
    from testcontainers.core.container import DockerContainer
    from testcontainers.core.image import DockerImage

    with (
        DockerImage(path=COLLECTOR_DIR, tag="secureshop-collector:test") as image,
        DockerContainer(str(image)).with_exposed_ports(COLLECTOR_PORT) as container,
    ):
        host = container.get_container_host_ip()
        url = f"http://{host}:{container.get_exposed_port(COLLECTOR_PORT)}"
        wait_for(lambda: _collector_healthy(url))
        yield url


@pytest.fixture
def redis_client(redis_url: str) -> Iterator[Redis]:
    """Direct access to the test Redis, emptied after each test."""
    client = Redis.from_url(redis_url)
    yield client
    client.flushdb()
    client.close()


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
def cached_client(
    engine: Engine,
    database_url: str,
    redis_url: str,
    redis_client: Redis,
    session_factory: sessionmaker[Session],
    clock: FakeClock,
    publisher: RecordingPublisher,
) -> Iterator[TestClient]:
    """The API with its Redis cache enabled (APP-008)."""
    app = create_app(db_ping=lambda: ping_database(engine))
    settings = make_settings(database_url, redis_url=redis_url)
    with running_client(configure_app(app, settings, session_factory, clock, publisher)) as c:
        yield c


@pytest.fixture
def down_redis_client(
    engine: Engine,
    database_url: str,
    session_factory: sessionmaker[Session],
    clock: FakeClock,
    publisher: RecordingPublisher,
) -> Iterator[TestClient]:
    """The API with a Redis URL configured, while Redis is down (APP-008)."""
    app = create_app(db_ping=lambda: ping_database(engine))
    settings = make_settings(database_url, redis_url=UNREACHABLE_REDIS_URL)
    with running_client(configure_app(app, settings, session_factory, clock, publisher)) as c:
        yield c


def _events_client(
    engine: Engine,
    database_url: str,
    collector_url: str,
    session_factory: sessionmaker[Session],
    clock: FakeClock,
    publisher: RecordingPublisher,
) -> Iterator[TestClient]:
    app = create_app(db_ping=lambda: ping_database(engine))
    settings = make_settings(database_url, collector_url=collector_url)
    configure_app(app, settings, session_factory, clock, publisher)
    # The real publisher of the application, the one the lifespan builds (APP-005).
    del app.dependency_overrides[get_event_publisher]
    with running_client(app) as c:
        yield c


@pytest.fixture
def collector_client(
    engine: Engine,
    database_url: str,
    collector_url: str,
    session_factory: sessionmaker[Session],
    clock: FakeClock,
    publisher: RecordingPublisher,
) -> Iterator[TestClient]:
    """The API sending its events to the real collector (APP-005)."""
    yield from _events_client(
        engine, database_url, collector_url, session_factory, clock, publisher
    )


@pytest.fixture
def down_collector_client(
    engine: Engine,
    database_url: str,
    session_factory: sessionmaker[Session],
    clock: FakeClock,
    publisher: RecordingPublisher,
) -> Iterator[TestClient]:
    """The API with a collector URL configured, while the collector is down (APP-005)."""
    yield from _events_client(
        engine, database_url, UNREACHABLE_COLLECTOR_URL, session_factory, clock, publisher
    )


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
