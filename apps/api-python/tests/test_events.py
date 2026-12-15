"""Events sent to the collector (APP-005).

The unit tests use a fake httpx transport (no network); the integration test talks to the
real collector, built from apps/collector-go/Dockerfile (decision D7).
"""

import json
import logging
import threading
import time
from collections.abc import Callable
from datetime import datetime

import httpx
import pytest
from fastapi.testclient import TestClient
from prometheus_client.parser import text_string_to_metric_families
from pydantic import ValidationError
from sqlalchemy.orm import Session, sessionmaker

from app.events import (
    CollectorEventPublisher,
    Event,
    EventType,
    LoggingEventPublisher,
)
from app.metrics import EVENT_OUTCOMES, EVENT_TYPES, ApiMetrics
from tests.conftest import make_settings, wait_for
from tests.test_auth import bearer, login, register
from tests.test_catalog import add_products

ALICE = "alice@example.com"
PASSWORD = "correct horse battery staple"
COLLECTOR = "http://collector:8081/"
FAKE_DATABASE_URL = "postgresql+psycopg://api@localhost:5432/secureshop"
ACCEPTED = {"status": "accepted"}

Handler = Callable[[httpx.Request], httpx.Response]


def new_metrics() -> ApiMetrics:
    return ApiMetrics(lambda: True)


def count(metrics: ApiMetrics, event_type: EventType, outcome: str) -> float:
    value = metrics.registry.get_sample_value(
        "api_events_total", {"type": event_type.value, "outcome": outcome}
    )
    assert value is not None
    return value


def publisher_with(
    handler: Handler, metrics: ApiMetrics, **kwargs: int | float
) -> CollectorEventPublisher:
    return CollectorEventPublisher(
        COLLECTOR, metrics, transport=httpx.MockTransport(handler), **kwargs
    )


def accept(_: httpx.Request) -> httpx.Response:
    return httpx.Response(202, json=ACCEPTED)


class BlockedCollector:
    """A collector that holds every request until it is released."""

    def __init__(self) -> None:
        self.started = threading.Event()
        self.release = threading.Event()

    def __call__(self, _: httpx.Request) -> httpx.Response:
        self.started.set()
        self.release.wait(timeout=10)
        return httpx.Response(202, json=ACCEPTED)


# --- Unit tests: the publisher on its own ------------------------------------


def test_payload_matches_the_collector_contract() -> None:
    requests: list[httpx.Request] = []

    def capture(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return accept(request)

    metrics = new_metrics()
    publisher = publisher_with(capture, metrics)
    publisher.publish(Event(EventType.LOGIN_FAILED))
    publisher.close()

    (request,) = requests
    assert request.method == "POST"
    assert str(request.url) == "http://collector:8081/events"
    assert request.headers["Content-Type"] == "application/json"
    body = json.loads(request.content)
    # Exactly the two fields the collector accepts: it rejects unknown ones (APP-004).
    assert set(body) == {"type", "occurred_at"}
    assert body["type"] == "LoginFailed"
    assert body["occurred_at"].endswith("Z")
    assert datetime.fromisoformat(body["occurred_at"]).tzinfo is not None
    assert count(metrics, EventType.LOGIN_FAILED, "sent") == 1


def test_publish_does_not_wait_for_a_slow_collector() -> None:
    collector = BlockedCollector()
    metrics = new_metrics()
    publisher = publisher_with(collector, metrics)

    started = time.perf_counter()
    for _ in range(3):
        publisher.publish(Event(EventType.LOGIN_SUCCEEDED))
    elapsed = time.perf_counter() - started

    # The collector holds the first request for up to 10 s; publish() did not wait for it.
    assert elapsed < 0.2
    collector.release.set()
    publisher.close()
    assert count(metrics, EventType.LOGIN_SUCCEEDED, "sent") == 3


def test_full_queue_drops_and_counts() -> None:
    collector = BlockedCollector()
    metrics = new_metrics()
    publisher = publisher_with(collector, metrics, queue_size=1)

    publisher.publish(Event(EventType.ORDER_CREATED))  # taken by the thread, held
    assert collector.started.wait(timeout=5)
    publisher.publish(Event(EventType.ORDER_CREATED))  # waits in the queue
    publisher.publish(Event(EventType.LOGIN_FAILED))  # queue full: dropped, no error

    assert count(metrics, EventType.LOGIN_FAILED, "dropped") == 1
    collector.release.set()
    publisher.close()
    assert count(metrics, EventType.ORDER_CREATED, "sent") == 2
    assert count(metrics, EventType.LOGIN_FAILED, "sent") == 0


def test_rejected_event_is_counted_as_failed() -> None:
    metrics = new_metrics()
    publisher = publisher_with(lambda _: httpx.Response(400, json={"error": "bad"}), metrics)
    publisher.publish(Event(EventType.ORDER_CREATED))
    publisher.close()

    assert count(metrics, EventType.ORDER_CREATED, "failed") == 1
    assert count(metrics, EventType.ORDER_CREATED, "sent") == 0


def test_failures_are_logged_once_per_outage(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="secureshop.events")
    outage = {"down": True}

    def flaky(request: httpx.Request) -> httpx.Response:
        if outage["down"]:
            raise httpx.ConnectError("connection refused", request=request)
        return accept(request)

    metrics = new_metrics()
    publisher = publisher_with(flaky, metrics)
    for _ in range(5):
        publisher.publish(Event(EventType.LOGIN_FAILED))
    wait_for(lambda: count(metrics, EventType.LOGIN_FAILED, "failed") == 5, timeout=5)
    outage["down"] = False
    publisher.publish(Event(EventType.LOGIN_FAILED))
    publisher.close()

    messages = [r.getMessage() for r in caplog.records]
    assert sum("collector unreachable" in m for m in messages) == 1
    assert sum("collector reachable again" in m for m in messages) == 1
    assert count(metrics, EventType.LOGIN_FAILED, "sent") == 1


def test_close_sends_pending_events() -> None:
    metrics = new_metrics()
    publisher = publisher_with(accept, metrics)
    for event_type in EventType:
        publisher.publish(Event(event_type))
    publisher.close()

    assert all(count(metrics, t, "sent") == 1 for t in EventType)


def test_close_gives_up_on_a_stuck_collector() -> None:
    collector = BlockedCollector()
    publisher = publisher_with(collector, new_metrics(), queue_size=1)
    publisher.publish(Event(EventType.ORDER_CREATED))
    assert collector.started.wait(timeout=5)
    publisher.publish(Event(EventType.ORDER_CREATED))

    started = time.perf_counter()
    publisher.close(timeout=0.2)
    # Shutdown is bounded: a stuck collector never holds the pod beyond the timeout.
    assert time.perf_counter() - started < 1
    collector.release.set()


def test_structured_log_is_kept(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="secureshop.events")
    publisher = publisher_with(accept, new_metrics())
    publisher.publish(Event(EventType.LOGIN_SUCCEEDED))
    publisher.close()

    logged = [json.loads(r.getMessage()) for r in caplog.records if r.getMessage()[:1] == "{"]
    assert [entry["type"] for entry in logged] == ["LoginSucceeded"]


def test_every_series_exists_from_the_start() -> None:
    metrics = new_metrics()
    for event_type in EVENT_TYPES:
        for outcome in EVENT_OUTCOMES:
            labels = {"type": event_type, "outcome": outcome}
            assert metrics.registry.get_sample_value("api_events_total", labels) == 0
    # The metrics module lists the types itself (no import cycle): both lists must agree.
    assert set(EVENT_TYPES) == {t.value for t in EventType}


# --- Configuration -----------------------------------------------------------


def test_collector_url_must_be_http() -> None:
    for url in ("file:///etc/passwd", "gopher://collector:8081", "collector:8081"):
        with pytest.raises(ValidationError):
            make_settings(FAKE_DATABASE_URL, collector_url=url)
    settings = make_settings(FAKE_DATABASE_URL, collector_url="http://collector:8081")
    assert str(settings.collector_url) == "http://collector:8081/"


def test_collector_disabled_without_url(client: TestClient) -> None:
    assert isinstance(client.app.state.events, LoggingEventPublisher)  # type: ignore[attr-defined]


# --- With the API --------------------------------------------------------------


def collector_counts(collector_url: str) -> dict[str, float]:
    """collector_events_total by type, read from the collector's /metrics."""
    response = httpx.get(f"{collector_url}/metrics", timeout=5)
    response.raise_for_status()
    counts = dict.fromkeys(EVENT_TYPES, 0.0)
    for family in text_string_to_metric_families(response.text):
        if family.name == "collector_events":
            for sample in family.samples:
                if sample.name == "collector_events_total":
                    counts[sample.labels["type"]] = sample.value
    return counts


def customer_order(client: TestClient, session_factory: sessionmaker[Session]) -> None:
    """One failed login, one successful login and one order: one event of each type."""
    (cable,) = add_products(session_factory, ("Câble", "19.90", 10))
    # 202 whether or not the account exists: registration does not reveal accounts.
    assert register(client, email=ALICE, password=PASSWORD).status_code == 202
    assert login(client, email=ALICE, password="not the password").status_code == 401
    response = login(client, email=ALICE, password=PASSWORD)
    assert response.status_code == 200, response.text
    order = client.post(
        "/orders",
        json={"items": [{"product_id": str(cable.id), "quantity": 1}]},
        headers=bearer(response.json()["access_token"]),
    )
    assert order.status_code == 201, order.text


def test_events_increment_the_collector_counters(
    collector_client: TestClient,
    collector_url: str,
    session_factory: sessionmaker[Session],
) -> None:
    before = collector_counts(collector_url)

    customer_order(collector_client, session_factory)

    expected = {name: value + 1 for name, value in before.items()}
    wait_for(lambda: collector_counts(collector_url) == expected, timeout=10)
    metrics: ApiMetrics = collector_client.app.state.metrics  # type: ignore[attr-defined]
    assert all(count(metrics, t, "sent") == 1 for t in EventType)


def test_api_works_when_the_collector_is_down(
    down_collector_client: TestClient,
    session_factory: sessionmaker[Session],
    scrape: Callable[[TestClient], str],
) -> None:
    # Every request succeeds: the collector being down changes nothing for the client.
    customer_order(down_collector_client, session_factory)

    expected = [f'api_events_total{{outcome="failed",type="{t}"}} 1.0' for t in EVENT_TYPES]
    wait_for(lambda: all(line in scrape(down_collector_client) for line in expected), timeout=10)
    assert 'api_events_total{outcome="dropped",type="LoginFailed"} 0.0' in scrape(
        down_collector_client
    )
