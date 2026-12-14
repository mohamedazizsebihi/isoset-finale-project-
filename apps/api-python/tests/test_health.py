"""Probes and database outages (APP-003).

Acceptance criterion: the behaviour of /readyz when the database is down is documented
and tested, with no cascading failure. The pods stay ready; the routes that need the
database answer 503 with Retry-After; the outage shows in api_db_up (tests/test_metrics.py).
"""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.main import create_app
from tests.conftest import FakeClock, RecordingPublisher, configure_app, running_client


def test_healthz_ok(client: TestClient) -> None:
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["cache-control"] == "no-store"


def test_healthz_ok_without_database(down_client: TestClient) -> None:
    # Restarting the API would not repair PostgreSQL: liveness ignores it.
    assert down_client.get("/healthz").status_code == 200


def test_readyz_ready_after_startup(client: TestClient) -> None:
    response = client.get("/readyz")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
    assert response.headers["cache-control"] == "no-store"


def test_readyz_stays_ready_when_database_is_down(down_client: TestClient) -> None:
    # The key test: if /readyz followed the database, every pod would leave the Service
    # at once and the whole site would go down with it.
    response = down_client.get("/readyz")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_readyz_503_before_startup() -> None:
    # Without the context manager, TestClient does not run the lifespan: the app is
    # in the state of a pod that has not finished starting.
    app = create_app(db_ping=lambda: True)

    response = TestClient(app).get("/readyz")

    assert response.status_code == 503
    assert response.json() == {"status": "starting"}
    assert response.headers["cache-control"] == "no-store"


def test_readyz_503_after_shutdown(
    settings: Settings,
    session_factory: sessionmaker[Session],
    clock: FakeClock,
    publisher: RecordingPublisher,
) -> None:
    app = configure_app(
        create_app(db_ping=lambda: True), settings, session_factory, clock, publisher
    )
    with running_client(app) as running:
        assert running.get("/readyz").status_code == 200

    # The lifespan has run its shutdown part: the pod no longer accepts traffic.
    assert TestClient(app).get("/readyz").status_code == 503


def test_products_503_with_retry_after_when_database_is_down(down_client: TestClient) -> None:
    response = down_client.get("/products")

    assert response.status_code == 503
    assert response.headers["retry-after"] == "5"
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {"detail": "Service temporarily unavailable"}


def test_login_503_when_database_is_down(down_client: TestClient) -> None:
    response = down_client.post(
        "/auth/login", json={"email": "alice@example.com", "password": "correct-horse-battery"}
    )

    assert response.status_code == 503


def test_outage_response_reveals_nothing_about_the_database(down_client: TestClient) -> None:
    body = down_client.get("/products").text

    for detail in ("127.0.0.1", "postgres", "psycopg", "OperationalError", "connection"):
        assert detail not in body


def test_probes_hidden_from_openapi(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]

    assert "/healthz" not in paths
    assert "/readyz" not in paths
