"""Security events, with the same contract as collector-go (APP-004).

APP-001 writes them to a structured log (decision D8). APP-005 adds
``CollectorEventPublisher``, which also sends them to the collector without ever making
a request wait for it: the request drops the event into a bounded in-memory queue, and a
single background thread posts it. Events never carry personal data: no e-mail, no IP
address, no user identifier.

Delivery is best effort. Events feed counters, not an audit trail: when the collector is
down or the queue is full, the event is lost, counted in ``api_events_total``, and still
present in the structured log.
"""

import json
import logging
import queue
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Protocol

import httpx
from fastapi import Request

from app.metrics import ApiMetrics

logger = logging.getLogger("secureshop.events")

DEFAULT_QUEUE_SIZE = 1000
DEFAULT_TIMEOUT_SECONDS = 0.5
# At shutdown (SIGTERM), pending events get this long to leave before the pod stops.
DRAIN_TIMEOUT_SECONDS = 2.0
EVENTS_PATH = "/events"


class EventType(StrEnum):
    LOGIN_SUCCEEDED = "LoginSucceeded"
    LOGIN_FAILED = "LoginFailed"
    ORDER_CREATED = "OrderCreated"


@dataclass(frozen=True)
class Event:
    type: EventType
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def to_payload(self) -> dict[str, str]:
        return {
            "type": self.type.value,
            "occurred_at": self.occurred_at.isoformat().replace("+00:00", "Z"),
        }


class EventPublisher(Protocol):
    def publish(self, event: Event) -> None: ...


class LoggingEventPublisher:
    """Writes each event as one JSON line; never raises into the request."""

    def publish(self, event: Event) -> None:
        try:
            logger.info(json.dumps(event.to_payload()))
        except Exception:  # an event must never break a request
            logger.exception("event could not be written")

    def close(self) -> None:
        """Nothing to release."""


# Put in the queue by close(): the worker stops when it reaches it.
_STOP = object()


class CollectorEventPublisher:
    """Logs each event, then sends it to the collector from a background thread.

    ``publish()`` never waits: a full queue drops the event (decision D3). One thread, so
    one connection to the collector per process, whatever the traffic (decision D2).
    """

    def __init__(
        self,
        collector_url: str,
        metrics: ApiMetrics,
        *,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        queue_size: int = DEFAULT_QUEUE_SIZE,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._url = collector_url.rstrip("/") + EVENTS_PATH
        self._metrics = metrics
        self._log = LoggingEventPublisher()
        self._queue: queue.Queue[object] = queue.Queue(maxsize=queue_size)
        # No redirects: an event goes to the configured collector and nowhere else.
        self._client = httpx.Client(
            timeout=timeout_seconds, transport=transport, follow_redirects=False
        )
        self._reachable = True
        self._thread = threading.Thread(target=self._run, name="event-sender", daemon=True)
        self._thread.start()

    def publish(self, event: Event) -> None:
        self._log.publish(event)
        try:
            self._queue.put_nowait(event)
        except queue.Full:
            self._metrics.events.labels(event.type.value, "dropped").inc()

    def close(self, timeout: float = DRAIN_TIMEOUT_SECONDS) -> None:
        """Send what is queued, for ``timeout`` seconds at most, then stop the thread."""
        try:
            self._queue.put(_STOP, timeout=timeout)
        except queue.Full:
            logger.warning("event queue still full at shutdown; pending events are lost")
        self._thread.join(timeout)
        if not self._thread.is_alive():
            self._client.close()

    def _run(self) -> None:
        while True:
            item = self._queue.get()
            if item is _STOP:
                return
            if isinstance(item, Event):
                self._send(item)

    def _send(self, event: Event) -> None:
        try:
            response = self._client.post(self._url, json=event.to_payload())
        except Exception as exc:  # the thread must survive anything the collector does
            # Class name only: the message may repeat the collector's address.
            self._failed(event, type(exc).__name__)
            return
        if response.status_code != httpx.codes.ACCEPTED:
            self._failed(event, f"HTTP {response.status_code}")
            return
        self._metrics.events.labels(event.type.value, "sent").inc()
        if not self._reachable:
            self._reachable = True
            logger.info("collector reachable again")

    def _failed(self, event: Event, reason: str) -> None:
        self._metrics.events.labels(event.type.value, "failed").inc()
        # One warning per outage, not one per event: the counter counts every failure.
        if self._reachable:
            self._reachable = False
            logger.warning("collector unreachable (%s); events are counted as failed", reason)


def get_event_publisher(request: Request) -> EventPublisher:
    """The publisher of the running application, set up by its lifespan (app/main.py)."""
    publisher: EventPublisher = request.app.state.events
    return publisher
