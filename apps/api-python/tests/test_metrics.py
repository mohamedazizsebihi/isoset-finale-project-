"""Prometheus metrics (APP-003).

Acceptance criterion: /metrics is not exposed through the public ingress. The code part
of the proof is here: /metrics only exists on the metrics port, never on the API port
that the ingress reaches. The deployment part (curl through the lab edge) needs K8S-003.
"""

import uuid
from collections.abc import Callable

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from prometheus_client.parser import text_string_to_metric_families
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.main import create_app
from tests.conftest import FakeClock, RecordingPublisher, configure_app, running_client
from tests.test_catalog import add_products
from tests.test_orders import customer

Scrape = Callable[[TestClient], str]


def samples(text: str, name: str) -> list[tuple[dict[str, str], float]]:
    """Every sample called ``name``, with its labels and value."""
    return [
        (sample.labels, sample.value)
        for family in text_string_to_metric_families(text)
        for sample in family.samples
        if sample.name == name
    ]


def value(text: str, name: str, **labels: str) -> float | None:
    for sample_labels, sample_value in samples(text, name):
        if sample_labels == labels:
            return sample_value
    return None


def test_metrics_not_served_on_api_port(client: TestClient) -> None:
    # The ingress only reaches the API port: there, /metrics does not exist.
    assert client.get("/metrics").status_code == 404


def test_metrics_served_on_metrics_port(client: TestClient, scrape: Scrape) -> None:
    text = scrape(client)

    assert "# TYPE api_http_requests_total counter" in text
    assert "# TYPE api_http_request_duration_seconds histogram" in text
    assert "# TYPE api_db_up gauge" in text
    assert "process_resident_memory_bytes" in text


def test_db_up_is_one_when_database_answers(client: TestClient, scrape: Scrape) -> None:
    assert value(scrape(client), "api_db_up") == 1.0


def test_db_up_drops_to_zero_when_database_is_down(down_client: TestClient, scrape: Scrape) -> None:
    # The outage is reported here, not by /readyz (see tests/test_health.py).
    assert value(scrape(down_client), "api_db_up") == 0.0


def test_outage_counted_as_503(down_client: TestClient, scrape: Scrape) -> None:
    down_client.get("/products")

    text = scrape(down_client)
    assert value(text, "api_http_requests_total", method="GET", route="/products", status="503")


def test_route_label_uses_route_template(client: TestClient, scrape: Scrape) -> None:
    product_id = str(uuid.uuid4())
    client.get(f"/products/{product_id}")

    text = scrape(client)
    assert (
        value(
            text,
            "api_http_requests_total",
            method="GET",
            route="/products/{product_id}",
            status="404",
        )
        == 1.0
    )
    assert product_id not in text


def test_unknown_paths_grouped_as_unmatched(client: TestClient, scrape: Scrape) -> None:
    # A scanner trying 100 URLs must create one series, not 100 (cardinality).
    for i in range(100):
        client.get(f"/scan-{i}/.env")

    text = scrape(client)
    assert (
        value(text, "api_http_requests_total", method="GET", route="unmatched", status="404")
        == 100.0
    )
    assert "scan-" not in text


def test_unknown_methods_grouped_as_other(client: TestClient, scrape: Scrape) -> None:
    client.request("BREW", "/products")

    text = scrape(client)
    assert value(text, "api_http_requests_total", method="other", route="/products", status="405")
    assert "BREW" not in text


def test_probes_not_counted(client: TestClient, scrape: Scrape) -> None:
    client.get("/healthz")
    client.get("/readyz")

    routes = {labels["route"] for labels, _ in samples(scrape(client), "api_http_requests_total")}
    assert "/healthz" not in routes
    assert "/readyz" not in routes


def test_duration_recorded(client: TestClient, scrape: Scrape) -> None:
    client.get("/products")

    text = scrape(client)
    assert (
        value(text, "api_http_request_duration_seconds_count", method="GET", route="/products")
        == 1.0
    )


def test_metrics_contain_no_personal_data(
    client: TestClient, scrape: Scrape, session_factory: sessionmaker[Session]
) -> None:
    [product] = add_products(session_factory, ("Câble", "19.90", 10))
    headers = customer(client, "alice@example.com")
    order = client.post(
        "/orders", json={"items": [{"product_id": str(product.id), "quantity": 1}]}, headers=headers
    )
    assert order.status_code == 201
    client.get("/auth/me", headers=headers)

    text = scrape(client)
    token = headers["Authorization"].removeprefix("Bearer ")
    for secret in ("alice@example.com", token, order.json()["id"], str(product.id)):
        assert secret not in text


def test_unhandled_error_counted_as_500(
    settings: Settings,
    session_factory: sessionmaker[Session],
    clock: FakeClock,
    publisher: RecordingPublisher,
    scrape: Scrape,
) -> None:
    app: FastAPI = configure_app(
        create_app(db_ping=lambda: True), settings, session_factory, clock, publisher
    )

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("unexpected")

    @app.get("/teapot")
    def teapot() -> None:
        raise HTTPException(status_code=418)

    with running_client(app, raise_server_exceptions=False) as test_client:
        assert test_client.get("/boom").status_code == 500
        assert test_client.get("/teapot").status_code == 418
        text = scrape(test_client)

    assert value(text, "api_http_requests_total", method="GET", route="/boom", status="500") == 1.0
    assert value(text, "api_http_requests_total", method="GET", route="/teapot", status="418")
