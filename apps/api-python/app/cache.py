"""Redis cache of the public catalogue (APP-008), cache-aside.

Only the public catalogue goes into Redis: no order, no account, no token (ADR-21). Redis is
an accelerator, never a dependency: every Redis error is handled as a cache miss, the
answer comes from PostgreSQL, and the error is counted in ``cache_errors_total``.

Keys:

- ``products:list:v1:gen``: generation number of the list pages. Incrementing it hides
  every page at once, without KEYS or SCAN (blocking, and denied by the ACL of K8S-008).
- ``products:list:v1:g{gen}:{limit}:{offset}``: one page of the list.
- ``product:v1:{id}``: one product.

The ``v1`` changes if the cached format changes, so that old entries are never read.
"""

import logging
import time
import uuid
from collections.abc import Callable

from fastapi import Request
from pydantic import BaseModel, ValidationError
from redis import Redis, RedisError
from redis.backoff import NoBackoff
from redis.retry import Retry

from app.metrics import ApiMetrics

logger = logging.getLogger(__name__)

LIST_GENERATION_KEY = "products:list:v1:gen"
# Bounded keys (cache pollution): 3 page sizes x 10 pages = at most 30 list keys per
# generation, whatever the clients send. Other pages are read from PostgreSQL.
CACHEABLE_PAGE_SIZES = frozenset({20, 50, 100})
CACHEABLE_PAGES = 10
# Circuit breaker: after a Redis error, Redis is skipped for this long.
BREAKER_SECONDS = 5.0
LIST_ENTITY = "product_list"
PRODUCT_ENTITY = "product"


def connect(url: str, timeout_seconds: float) -> Redis:
    """A client that gives up fast: no retry, short timeouts.

    redis-py retries three times with a backoff by default: with Redis down, a request
    would wait seconds for a cache meant to save milliseconds. The connection is opened
    lazily, at the first command, so a Redis outage never blocks the startup.
    """
    return Redis.from_url(
        url,
        socket_timeout=timeout_seconds,
        socket_connect_timeout=timeout_seconds,
        retry=Retry(NoBackoff(), 0),
    )


def product_key(product_id: uuid.UUID) -> str:
    return f"product:v1:{product_id}"


class ProductCache:
    """Cache-aside for the catalogue; disabled when ``client`` is None (no Redis URL)."""

    def __init__(
        self,
        client: Redis | None,
        metrics: ApiMetrics,
        *,
        ttl_seconds: int,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._client = client
        self._metrics = metrics
        self._ttl = ttl_seconds
        self._clock = clock
        self._skip_until = 0.0

    def close(self) -> None:
        if self._client is not None:
            self._client.close()

    def _usable(self) -> Redis | None:
        if self._client is None or self._clock() < self._skip_until:
            return None
        return self._client

    def _failed(self, operation: str, exc: Exception) -> None:
        self._metrics.cache_errors.labels(operation).inc()
        # Class name only: the message may contain the URL, password included.
        logger.warning("redis %s failed: %s", operation, type(exc).__name__)
        self._skip_until = self._clock() + BREAKER_SECONDS

    def _corrupted(self, key: str) -> None:
        self._metrics.cache_errors.labels("decode").inc()
        logger.warning("ignored an invalid cache entry: %s", key)

    def page_key(self, limit: int, offset: int) -> str | None:
        """Key of a list page, or None if this page is not cached."""
        if limit not in CACHEABLE_PAGE_SIZES or offset % limit or offset >= CACHEABLE_PAGES * limit:
            return None
        client = self._usable()
        if client is None:
            return None
        try:
            raw = client.get(LIST_GENERATION_KEY)
        except RedisError as exc:
            self._failed("get", exc)
            return None
        try:
            generation = int(raw or 0)
        except ValueError:
            self._corrupted(LIST_GENERATION_KEY)
            return None
        # The generation is read before PostgreSQL: if a write happens meanwhile, the
        # page is stored under the old generation, which is never read again.
        return f"products:list:v1:g{generation}:{limit}:{offset}"

    def get[M: BaseModel](self, key: str | None, model: type[M], entity: str) -> M | None:
        if key is None:
            return None
        client = self._usable()
        if client is None:
            return None
        try:
            raw = client.get(key)
        except RedisError as exc:
            self._failed("get", exc)
            return None
        if raw is None:
            self._metrics.cache_misses.labels(entity).inc()
            return None
        try:
            # Revalidated like a request body: a corrupted or foreign value is rejected.
            value = model.model_validate_json(raw)  # type: ignore[arg-type]
        except ValidationError:
            self._corrupted(key)
            return None
        self._metrics.cache_hits.labels(entity).inc()
        return value

    def set(self, key: str | None, value: BaseModel) -> None:
        if key is None:
            return
        client = self._usable()
        if client is None:
            return
        try:
            client.set(key, value.model_dump_json(), ex=self._ttl)
        except RedisError as exc:
            self._failed("set", exc)

    def invalidate(self, product_id: uuid.UUID | None = None) -> None:
        """After a write committed in PostgreSQL: hide every list page, drop the product.

        The circuit breaker is ignored here: writes are rare, and a missed invalidation
        would leave stale data for a whole TTL.
        """
        if self._client is None:
            return
        try:
            pipeline = self._client.pipeline(transaction=False)
            pipeline.incr(LIST_GENERATION_KEY)
            if product_id is not None:
                pipeline.delete(product_key(product_id))
            pipeline.execute()
        except RedisError as exc:
            self._failed("invalidate", exc)


def get_cache(request: Request) -> ProductCache:
    return request.app.state.cache
