"""Redis cache of the catalogue (APP-008), on a real Redis and a real PostgreSQL.

Acceptance criteria covered here: hit, miss, expiry and invalidation; the API answers
normally when Redis is down; no order and no personal data in Redis; the cache metrics
on /metrics.
"""

import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from decimal import Decimal

from fastapi.testclient import TestClient
from redis import ConnectionError as RedisConnectionError
from redis import Redis
from sqlalchemy import Engine, update
from sqlalchemy.orm import Session, sessionmaker

from app.cache import BREAKER_SECONDS, LIST_GENERATION_KEY, ProductCache, product_key
from app.catalog import PUBLIC_CACHE_CONTROL, ProductOut
from app.db import Product
from app.main import create_app
from app.metrics import ApiMetrics, ping_database
from app.staff import AppRole, get_staff_authenticator
from tests.conftest import (
    FakeClock,
    RecordingPublisher,
    configure_app,
    make_settings,
    running_client,
)
from tests.test_auth import bearer
from tests.test_catalog import STAFF_TOKEN, VALID_PRODUCT, FakeStaffAuthenticator, add_products
from tests.test_metrics import value
from tests.test_orders import customer, order_body

Scrape = Callable[[TestClient], str]
FIRST_PAGE_KEY = "products:list:v1:g0:20:0"


@contextmanager
def api_with_redis(
    engine: Engine,
    database_url: str,
    redis_url: str,
    session_factory: sessionmaker[Session],
    **settings: object,
) -> Iterator[TestClient]:
    app = create_app(db_ping=lambda: ping_database(engine))
    configure_app(
        app,
        make_settings(database_url, redis_url=redis_url, **settings),
        session_factory,
        FakeClock(),
        RecordingPublisher(),
    )
    with running_client(app) as test_client:
        yield test_client


def as_catalog_manager(test_client: TestClient) -> dict[str, str]:
    authenticator = FakeStaffAuthenticator({AppRole.CATALOG_MANAGER})
    overrides = test_client.app.dependency_overrides  # type: ignore[attr-defined]
    overrides[get_staff_authenticator] = lambda: authenticator
    return bearer(STAFF_TOKEN)


def set_price_in_database(
    factory: sessionmaker[Session], product_id: uuid.UUID, price: str
) -> None:
    """A change the API does not know about: only the TTL can make it visible."""
    with factory() as session:
        session.execute(update(Product).where(Product.id == product_id).values(price=price))
        session.commit()


def prices(test_client: TestClient) -> list[str]:
    return [item["price"] for item in test_client.get("/products").json()["items"]]


# --- Hit, miss, expiry ---------------------------------------------------------------


def test_first_read_is_a_miss_then_fills_the_cache(
    cached_client: TestClient,
    redis_client: Redis,
    session_factory: sessionmaker[Session],
    scrape: Scrape,
) -> None:
    add_products(session_factory, ("Câble", "19.90", 10))

    assert cached_client.get("/products").status_code == 200

    assert redis_client.exists(FIRST_PAGE_KEY)
    assert 0 < redis_client.ttl(FIRST_PAGE_KEY) <= 120
    text = scrape(cached_client)
    assert value(text, "cache_misses_total", entity="product_list") == 1.0
    assert value(text, "cache_hits_total", entity="product_list") == 0.0


def test_second_read_is_served_from_cache(
    cached_client: TestClient, session_factory: sessionmaker[Session], scrape: Scrape
) -> None:
    (cable,) = add_products(session_factory, ("Câble", "19.90", 10))
    assert prices(cached_client) == ["19.90"]
    assert cached_client.get(f"/products/{cable.id}").json()["price"] == "19.90"

    set_price_in_database(session_factory, cable.id, "99.00")

    # Served by Redis: PostgreSQL, which now says 99.00, is not read.
    assert prices(cached_client) == ["19.90"]
    assert cached_client.get(f"/products/{cable.id}").json()["price"] == "19.90"
    text = scrape(cached_client)
    assert value(text, "cache_hits_total", entity="product_list") == 1.0
    assert value(text, "cache_hits_total", entity="product") == 1.0


def test_entry_expires_after_ttl(
    engine: Engine,
    database_url: str,
    redis_url: str,
    redis_client: Redis,
    session_factory: sessionmaker[Session],
) -> None:
    (cable,) = add_products(session_factory, ("Câble", "19.90", 10))
    with api_with_redis(
        engine, database_url, redis_url, session_factory, cache_ttl_seconds=1
    ) as test_client:
        assert prices(test_client) == ["19.90"]
        set_price_in_database(session_factory, cable.id, "99.00")
        assert prices(test_client) == ["19.90"]

        time.sleep(1.5)

        assert prices(test_client) == ["99.00"]


# --- Invalidation ---------------------------------------------------------------------


def test_update_invalidates_list_and_product(
    cached_client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    (cable,) = add_products(session_factory, ("Câble", "19.90", 10))
    assert prices(cached_client) == ["19.90"]
    assert cached_client.get(f"/products/{cable.id}").json()["price"] == "19.90"

    body = VALID_PRODUCT | {"name": "Câble", "price": "17.50"}
    response = cached_client.put(
        f"/products/{cable.id}", json=body, headers=as_catalog_manager(cached_client)
    )
    assert response.status_code == 200, response.text

    assert prices(cached_client) == ["17.50"]
    assert cached_client.get(f"/products/{cable.id}").json()["price"] == "17.50"


def test_create_invalidates_list(
    cached_client: TestClient, redis_client: Redis, session_factory: sessionmaker[Session]
) -> None:
    add_products(session_factory, ("Câble", "19.90", 10))
    assert cached_client.get("/products").json()["total"] == 1

    headers = as_catalog_manager(cached_client)
    assert cached_client.post("/products", json=VALID_PRODUCT, headers=headers).status_code == 201

    assert cached_client.get("/products").json()["total"] == 2
    assert redis_client.get(LIST_GENERATION_KEY) == b"1"


# --- Redis down -----------------------------------------------------------------------


def test_api_works_when_redis_is_down(
    down_redis_client: TestClient, session_factory: sessionmaker[Session], scrape: Scrape
) -> None:
    (cable,) = add_products(session_factory, ("Câble", "19.90", 10))
    started = time.perf_counter()
    listing = down_redis_client.get("/products")
    product = down_redis_client.get(f"/products/{cable.id}")
    created = down_redis_client.post(
        "/products", json=VALID_PRODUCT, headers=as_catalog_manager(down_redis_client)
    )
    elapsed = time.perf_counter() - started

    assert listing.status_code == 200
    assert [item["name"] for item in listing.json()["items"]] == ["Câble"]
    assert listing.headers["cache-control"] == PUBLIC_CACHE_CONTROL
    assert product.status_code == 200
    assert created.status_code == 201
    # No retry, no long timeout: Redis down costs almost nothing.
    assert elapsed < 2
    text = scrape(down_redis_client)
    # One failed read, then the circuit breaker skips Redis for the product read.
    assert value(text, "cache_errors_total", operation="get") == 1.0
    # Invalidation ignores the breaker: a lost one would leave stale data for a TTL.
    assert value(text, "cache_errors_total", operation="invalidate") == 1.0


class FailingRedis:
    """Stands for a Redis that does not answer; counts the attempts."""

    def __init__(self) -> None:
        self.calls = 0

    def get(self, _key: str) -> bytes:
        self.calls += 1
        raise RedisConnectionError("Connection refused")


def test_circuit_breaker_skips_redis_after_error() -> None:
    now = [100.0]
    redis = FailingRedis()
    metrics = ApiMetrics(lambda: True)
    cache = ProductCache(
        redis,  # type: ignore[arg-type]
        metrics,
        ttl_seconds=60,
        clock=lambda: now[0],
    )

    assert cache.get("product:v1:x", ProductOut, "product") is None
    assert cache.get("product:v1:x", ProductOut, "product") is None
    assert redis.calls == 1  # the second read went straight to PostgreSQL

    now[0] += BREAKER_SECONDS
    assert cache.get("product:v1:x", ProductOut, "product") is None
    assert redis.calls == 2  # Redis is tried again after the pause


class ReadOnlyRedis:
    """Answers reads (always a miss) but refuses writes, like a Redis out of memory."""

    def get(self, _key: str) -> None:
        return None

    def set(self, *_args: object, **_kwargs: object) -> None:
        raise RedisConnectionError("OOM command not allowed")


def test_failed_write_is_counted_and_ignored(session_factory: sessionmaker[Session]) -> None:
    metrics = ApiMetrics(lambda: True)
    cache = ProductCache(ReadOnlyRedis(), metrics, ttl_seconds=60)  # type: ignore[arg-type]
    (cable,) = add_products(session_factory, ("Câble", "19.90", 10))
    product = ProductOut.model_validate(cable)

    assert cache.get(product_key(cable.id), ProductOut, "product") is None
    cache.set(product_key(cable.id), product)  # no exception reaches the route

    assert metrics.cache_errors.labels("set")._value.get() == 1.0


# --- What never goes into Redis ------------------------------------------------------


def test_no_personal_data_in_redis(
    cached_client: TestClient, redis_client: Redis, session_factory: sessionmaker[Session]
) -> None:
    cable, charger = add_products(session_factory, ("Câble", "19.90", 10), ("Chargeur", "44.90", 2))
    email = "alice.cache@example.com"
    alice = customer(cached_client, email)
    order = cached_client.post("/orders", json=order_body((cable, 2), (charger, 1)), headers=alice)
    assert order.status_code == 201, order.text
    assert cached_client.get("/orders", headers=alice).status_code == 200
    assert cached_client.get(f"/orders/{order.json()['id']}", headers=alice).status_code == 200
    assert cached_client.get("/auth/me", headers=alice).status_code == 200
    cached_client.get("/products")
    cached_client.get(f"/products/{cable.id}")

    keys = redis_client.keys("*")
    assert keys, "the catalogue should be cached"
    assert all(key.startswith(b"product") for key in keys)
    stored = b"".join(redis_client.get(key) or b"" for key in keys)
    for secret in (email.encode(), order.json()["id"].encode(), b"argon2", b"Bearer"):
        assert secret not in stored


def test_unusual_pages_and_404_are_not_cached(
    cached_client: TestClient, redis_client: Redis, session_factory: sessionmaker[Session]
) -> None:
    add_products(session_factory, ("Câble", "19.90", 10))
    for query in ("limit=7", "limit=20&offset=5", "limit=20&offset=200", "limit=100&offset=50"):
        assert cached_client.get(f"/products?{query}").status_code == 200, query
    assert cached_client.get(f"/products/{uuid.uuid4()}").status_code == 404

    assert redis_client.dbsize() == 0

    # The last cacheable page (10th page of 100) is cached.
    assert cached_client.get("/products?limit=100&offset=900").status_code == 200
    assert redis_client.keys("products:list:*") == [b"products:list:v1:g0:100:900"]


def test_corrupted_entry_is_ignored(
    cached_client: TestClient,
    redis_client: Redis,
    session_factory: sessionmaker[Session],
    scrape: Scrape,
) -> None:
    (cable,) = add_products(session_factory, ("Câble", "19.90", 10))
    redis_client.set(product_key(cable.id), b'{"id": "not-a-uuid", "price": "0.01"}')
    redis_client.set(LIST_GENERATION_KEY, b"not-a-number")

    product = cached_client.get(f"/products/{cable.id}")
    listing = cached_client.get("/products")

    assert product.status_code == 200
    assert Decimal(product.json()["price"]) == Decimal("19.90")
    assert listing.json()["items"][0]["price"] == "19.90"
    assert value(scrape(cached_client), "cache_errors_total", operation="decode") == 2.0


def test_cached_response_keeps_cache_control(
    cached_client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    (cable,) = add_products(session_factory, ("Câble", "19.90", 10))
    for path in ("/products", f"/products/{cable.id}"):
        from_database = cached_client.get(path)
        from_redis = cached_client.get(path)
        assert from_redis.json() == from_database.json()
        assert from_database.headers["cache-control"] == PUBLIC_CACHE_CONTROL
        assert from_redis.headers["cache-control"] == PUBLIC_CACHE_CONTROL


def test_cache_metrics_exposed(client: TestClient, scrape: Scrape) -> None:
    """Every series exists from the start, at 0, even with the cache disabled."""
    text = scrape(client)
    for entity in ("product_list", "product"):
        assert value(text, "cache_hits_total", entity=entity) == 0.0
        assert value(text, "cache_misses_total", entity=entity) == 0.0
    for operation in ("get", "set", "invalidate", "decode"):
        assert value(text, "cache_errors_total", operation=operation) == 0.0


def test_cache_disabled_without_redis_url(
    client: TestClient, redis_client: Redis, session_factory: sessionmaker[Session]
) -> None:
    (cable,) = add_products(session_factory, ("Câble", "19.90", 10))
    assert prices(client) == ["19.90"]

    set_price_in_database(session_factory, cable.id, "99.00")

    assert prices(client) == ["99.00"]
    assert redis_client.dbsize() == 0
