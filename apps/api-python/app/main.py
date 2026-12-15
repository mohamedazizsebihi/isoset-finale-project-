"""FastAPI application of SecureShop."""

import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from prometheus_client import start_http_server
from sqlalchemy.exc import InterfaceError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError

from app import auth, catalog, health, orders
from app.cache import ProductCache, connect
from app.config import Settings, get_settings
from app.db import get_engine
from app.events import CollectorEventPublisher, LoggingEventPublisher
from app.metrics import ApiMetrics, DatabasePing, metrics_middleware, ping_database

logger = logging.getLogger(__name__)

PRIVATE_PREFIXES = ("/auth", "/orders")
DB_RETRY_AFTER_SECONDS = 5
# Connection refused or lost, connect timeout, pool exhausted: the database is unavailable.
DATABASE_UNAVAILABLE_ERRORS = (OperationalError, InterfaceError, PoolTimeoutError)
_HIDDEN_ERROR_KEYS = {"input", "ctx", "url"}


async def _validation_error(_: Request, exc: Exception) -> JSONResponse:
    """Same 422 as FastAPI, without echoing the submitted values (passwords included)."""
    if not isinstance(exc, RequestValidationError):  # pragma: no cover - registered for it only
        raise exc
    errors = [
        {key: value for key, value in error.items() if key not in _HIDDEN_ERROR_KEYS}
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content=jsonable_encoder({"detail": errors}),
    )


async def _no_store_on_private_routes(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    response = await call_next(request)
    # Private routes and any authenticated request (even on a public route) are never
    # cached by Cloudflare, Nginx or the browser (web cache deception, M8).
    if request.url.path.startswith(PRIVATE_PREFIXES) or "authorization" in request.headers:
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
    return response


async def _database_unavailable(_: Request, exc: Exception) -> JSONResponse:
    """503 rather than 500: the code is fine, the database is not; the client may retry.

    The pod stays ready (see app/health.py): only the routes that need the database fail,
    and the outage shows in the api_db_up metric.
    """
    logger.warning("database unavailable: %s", type(exc).__name__)
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": "Service temporarily unavailable"},
        headers={"Retry-After": str(DB_RETRY_AFTER_SECONDS), "Cache-Control": "no-store"},
    )


def _ping_configured_database() -> bool:  # pragma: no cover - production wiring
    return ping_database(get_engine())


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Loading the settings here makes an invalid configuration crash the pod at startup
    # (visible at once) instead of failing at the first login. The tests replace
    # get_settings through dependency_overrides, which this lookup honours.
    settings_provider: Callable[[], Settings] = app.dependency_overrides.get(
        get_settings, get_settings
    )
    settings = settings_provider()
    if settings.redis_url is not None:
        app.state.cache = ProductCache(
            connect(settings.redis_url.get_secret_value(), settings.redis_timeout_seconds),
            app.state.metrics,
            ttl_seconds=settings.cache_ttl_seconds,
        )
    if settings.collector_url is not None:
        app.state.events = CollectorEventPublisher(
            str(settings.collector_url),
            app.state.metrics,
            timeout_seconds=settings.collector_timeout_seconds,
            queue_size=settings.event_queue_size,
        )
    server, thread = start_http_server(
        settings.metrics_port, addr=settings.metrics_host, registry=app.state.metrics.registry
    )
    app.state.metrics_server = server
    app.state.ready = True
    try:
        yield
    finally:
        app.state.ready = False
        # Pending events leave first (2 s at most), while the metrics still count them.
        app.state.events.close()
        app.state.cache.close()
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def create_app(*, db_ping: DatabasePing | None = None) -> FastAPI:
    app = FastAPI(title="SecureShop API", version="0.1.0", lifespan=_lifespan)
    # Not ready until the lifespan has run: /readyz answers 503 meanwhile.
    app.state.ready = False
    app.state.metrics = ApiMetrics(db_ping or _ping_configured_database)
    # Disabled until the lifespan reads SECURESHOP_REDIS_URL (APP-008, decision D1).
    app.state.cache = ProductCache(None, app.state.metrics, ttl_seconds=1)
    # Structured log only, until the lifespan reads SECURESHOP_COLLECTOR_URL (APP-005, D1).
    app.state.events = LoggingEventPublisher()
    app.add_exception_handler(RequestValidationError, _validation_error)
    for error in DATABASE_UNAVAILABLE_ERRORS:
        app.add_exception_handler(error, _database_unavailable)
    app.middleware("http")(_no_store_on_private_routes)
    # Added last, so it runs first and measures everything, including the other middleware.
    app.middleware("http")(metrics_middleware(app.state.metrics))
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(catalog.router)
    app.include_router(orders.router)
    return app


app = create_app()
