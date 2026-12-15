"""Prometheus metrics of the API (APP-003).

They are served by a separate HTTP server on their own port (``metrics_port``), never on
the API port: the Service targeted by the ingress only publishes the API port, so
``/metrics`` cannot be reached from the Internet, whatever the ingress routes say.

Label values always come from short, known lists (route templates, HTTP methods, status
codes). A raw path or an identifier in a label would let anyone create unlimited series
and exhaust Prometheus memory, and would leak identifiers into the metrics.
"""

import logging
import time
from collections.abc import Awaitable, Callable, Iterator

from fastapi import Request, Response
from prometheus_client import (
    CollectorRegistry,
    Counter,
    GCCollector,
    Histogram,
    PlatformCollector,
    ProcessCollector,
)
from prometheus_client.core import GaugeMetricFamily
from prometheus_client.registry import Collector
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)

# Kubernetes probes run every few seconds: counting them would drown the real traffic.
PROBE_PATHS = frozenset({"/healthz", "/readyz"})
KNOWN_METHODS = frozenset({"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"})
UNMATCHED_ROUTE = "unmatched"
OTHER_METHOD = "other"
# From 5 ms to 2.5 s: the API answers in tens of milliseconds, a database outage in ~2 s.
DURATION_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5)
CACHE_ENTITIES = ("product_list", "product")
CACHE_OPERATIONS = ("get", "set", "invalidate", "decode")
# Events sent to the collector (APP-005). Same values as app.events.EventType, listed here
# so that this module does not import app.events (which imports it).
EVENT_TYPES = ("LoginSucceeded", "LoginFailed", "OrderCreated")
EVENT_OUTCOMES = ("sent", "failed", "dropped")
_DB_UP_HELP = "1 if this pod reached PostgreSQL at the last scrape, 0 otherwise."

DatabasePing = Callable[[], bool]


def ping_database(engine: Engine) -> bool:
    """Run ``SELECT 1``; any database error means the database is down for this pod."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        # Class name only: the message may contain the host and the user of the URL.
        logger.warning("database ping failed: %s", type(exc).__name__)
        return False
    return True


class _DatabaseCollector(Collector):
    """Publishes ``api_db_up``, measured when Prometheus scrapes (every 15 to 30 s).

    The probes never touch the database (no cascading failure); this metric, and the
    ApiDatabaseDown alert built on it, are how a database outage becomes visible.
    """

    def __init__(self, ping: DatabasePing) -> None:
        self._ping = ping

    def describe(self) -> Iterator[GaugeMetricFamily]:
        # Without describe(), registering the collector could ping the database.
        yield GaugeMetricFamily("api_db_up", _DB_UP_HELP)

    def collect(self) -> Iterator[GaugeMetricFamily]:
        yield GaugeMetricFamily("api_db_up", _DB_UP_HELP, value=1.0 if self._ping() else 0.0)


class ApiMetrics:
    """The metrics of one application, in their own registry.

    A dedicated registry, rather than the global one, gives each test a fresh set of
    counters and avoids "duplicated timeseries" errors when several apps are created.
    """

    def __init__(self, db_ping: DatabasePing) -> None:
        self.registry = CollectorRegistry()
        ProcessCollector(registry=self.registry)
        PlatformCollector(registry=self.registry)
        GCCollector(registry=self.registry)
        self.requests = Counter(
            "api_http_requests",
            "HTTP requests handled by the API.",
            ["method", "route", "status"],
            registry=self.registry,
        )
        self.duration = Histogram(
            "api_http_request_duration_seconds",
            "Time spent handling an HTTP request.",
            ["method", "route"],
            buckets=DURATION_BUCKETS,
            registry=self.registry,
        )
        self.registry.register(_DatabaseCollector(db_ping))
        # Redis cache of the catalogue (APP-008). Hit ratio: hits / (hits + misses).
        self.cache_hits = Counter(
            "cache_hits", "Reads served by Redis.", ["entity"], registry=self.registry
        )
        self.cache_misses = Counter(
            "cache_misses",
            "Reads absent from Redis, answered by PostgreSQL.",
            ["entity"],
            registry=self.registry,
        )
        self.cache_errors = Counter(
            "cache_errors",
            "Redis down, too slow, or an invalid cached value.",
            ["operation"],
            registry=self.registry,
        )
        # Every series exists from the start, at 0: rate() and alerts need no special case.
        for entity in CACHE_ENTITIES:
            self.cache_hits.labels(entity)
            self.cache_misses.labels(entity)
        for operation in CACHE_OPERATIONS:
            self.cache_errors.labels(operation)
        # Events for the collector (APP-005): a rising "failed" or "dropped" is a collector
        # outage that the API otherwise survives silently.
        self.events = Counter(
            "api_events",
            "Events for the collector, by outcome: sent, failed (collector down, slow or"
            " refusing), dropped (queue full).",
            ["type", "outcome"],
            registry=self.registry,
        )
        for event_type in EVENT_TYPES:
            for outcome in EVENT_OUTCOMES:
                self.events.labels(event_type, outcome)

    def observe(self, method: str, route: str, status: int, seconds: float) -> None:
        method_label = method if method in KNOWN_METHODS else OTHER_METHOD
        self.requests.labels(method_label, route, str(status)).inc()
        self.duration.labels(method_label, route).observe(seconds)


def _route_label(request: Request) -> str:
    """The route template (``/orders/{order_id}``), never the raw path."""
    path = getattr(request.scope.get("route"), "path", None)
    return path if isinstance(path, str) else UNMATCHED_ROUTE


def metrics_middleware(
    metrics: ApiMetrics,
) -> Callable[[Request, Callable[[Request], Awaitable[Response]]], Awaitable[Response]]:
    async def middleware(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.url.path in PROBE_PATHS:
            return await call_next(request)
        started = time.perf_counter()
        # An exception that escapes the handlers becomes a 500 for the client.
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            metrics.observe(
                request.method, _route_label(request), status, time.perf_counter() - started
            )

    return middleware
