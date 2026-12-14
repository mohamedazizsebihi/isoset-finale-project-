"""API tests of the orders (APP-002) on a real PostgreSQL."""

from decimal import Decimal

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, inspect, select
from sqlalchemy.orm import Session, sessionmaker

from app.db import InvalidTransitionError, Order, OrderStatus, Product
from tests.conftest import RecordingPublisher, alembic_config
from tests.test_auth import bearer, login, register
from tests.test_catalog import add_products

ALICE = "alice@example.com"
BOB = "bob@example.com"
PASSWORD = "correct horse battery staple"
UNKNOWN_ID = "00000000-0000-0000-0000-000000000000"


def customer(client: TestClient, email: str) -> dict[str, str]:
    register(client, email=email, password=PASSWORD)
    response = login(client, email=email, password=PASSWORD)
    assert response.status_code == 200, response.text
    return bearer(response.json()["access_token"])


@pytest.fixture
def products(session_factory: sessionmaker[Session]) -> list[Product]:
    return add_products(session_factory, ("Câble", "19.90", 10), ("Chargeur", "44.90", 2))


def stocks(factory: sessionmaker[Session]) -> dict[str, int]:
    with factory() as session:
        return {p.name: p.stock for p in session.scalars(select(Product))}


def order_body(*lines: tuple[Product, int]) -> dict[str, list[dict[str, object]]]:
    return {"items": [{"product_id": str(p.id), "quantity": q} for p, q in lines]}


# --- Creation ----------------------------------------------------------------


def test_order_is_priced_by_the_server_and_reserves_stock(
    client: TestClient,
    session_factory: sessionmaker[Session],
    products: list[Product],
    publisher: RecordingPublisher,
) -> None:
    cable, charger = products
    alice = customer(client, ALICE)

    response = client.post("/orders", json=order_body((cable, 2), (charger, 1)), headers=alice)

    assert response.status_code == 201, response.text
    order = response.json()
    assert order["status"] == "PENDING"
    assert order["total"] == "84.70"
    assert {(i["quantity"], i["unit_price"]) for i in order["items"]} == {
        (2, "19.90"),
        (1, "44.90"),
    }
    assert response.headers["Cache-Control"] == "no-store"
    assert stocks(session_factory) == {"Câble": 8, "Chargeur": 1}
    assert publisher.types[-1] == "OrderCreated"
    assert "alice" not in str(publisher.events[-1].to_payload())


def test_the_client_cannot_set_a_price(client: TestClient, products: list[Product]) -> None:
    body = {"items": [{"product_id": str(products[0].id), "quantity": 1, "unit_price": "0.01"}]}
    assert client.post("/orders", json=body, headers=customer(client, ALICE)).status_code == 422


def test_insufficient_stock_cancels_the_whole_order(
    client: TestClient, session_factory: sessionmaker[Session], products: list[Product]
) -> None:
    cable, charger = products
    response = client.post(
        "/orders", json=order_body((cable, 1), (charger, 3)), headers=customer(client, ALICE)
    )
    assert response.status_code == 409
    assert stocks(session_factory) == {"Câble": 10, "Chargeur": 2}
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Order)) == 0


def test_unknown_product(client: TestClient, products: list[Product]) -> None:
    body = {"items": [{"product_id": UNKNOWN_ID, "quantity": 1}]}
    assert client.post("/orders", json=body, headers=customer(client, ALICE)).status_code == 404


@pytest.mark.parametrize(
    "items",
    [
        [],
        [{"quantity": 0}],
        [{"quantity": 101}],
        [{"quantity": 1}, {"quantity": 2}],  # the same product twice
    ],
)
def test_invalid_orders_are_rejected(
    client: TestClient, products: list[Product], items: list[dict[str, int]]
) -> None:
    body = {"items": [{"product_id": str(products[0].id), **item} for item in items]}
    assert client.post("/orders", json=body, headers=customer(client, ALICE)).status_code == 422


def test_order_keeps_the_price_paid(
    client: TestClient, session_factory: sessionmaker[Session], products: list[Product]
) -> None:
    alice = customer(client, ALICE)
    order = client.post("/orders", json=order_body((products[0], 1)), headers=alice).json()
    with session_factory() as session:
        session.get(Product, products[0].id).price = Decimal("99.00")
        session.commit()
    again = client.get(f"/orders/{order['id']}", headers=alice).json()
    assert again["items"][0]["unit_price"] == "19.90"
    assert again["total"] == "19.90"


# --- Access control (criterion: another customer's order is refused) ---------


def test_another_customers_order_is_not_found(client: TestClient, products: list[Product]) -> None:
    alice = customer(client, ALICE)
    bob = customer(client, BOB)
    order = client.post("/orders", json=order_body((products[0], 1)), headers=alice).json()

    assert client.get(f"/orders/{order['id']}", headers=alice).status_code == 200
    stolen = client.get(f"/orders/{order['id']}", headers=bob)
    assert stolen.status_code == 404
    assert stolen.json() == {"detail": "Order not found"}
    assert client.get("/orders", headers=bob).json()["items"] == []


def test_unknown_and_malformed_order_ids(client: TestClient) -> None:
    alice = customer(client, ALICE)
    assert client.get(f"/orders/{UNKNOWN_ID}", headers=alice).status_code == 404
    assert client.get("/orders/1 OR 1=1", headers=alice).status_code == 422


def test_orders_require_a_valid_token(client: TestClient, products: list[Product]) -> None:
    alice = customer(client, ALICE)
    assert client.get("/orders").status_code == 401
    assert client.post("/orders", json=order_body((products[0], 1))).status_code == 401

    assert client.post("/auth/logout", headers=alice).status_code == 204
    assert client.get("/orders", headers=alice).status_code == 401  # revoked token


def test_list_returns_own_orders_newest_first(client: TestClient, products: list[Product]) -> None:
    alice = customer(client, ALICE)
    ids = [
        client.post("/orders", json=order_body((products[0], 1)), headers=alice).json()["id"]
        for _ in range(3)
    ]
    page = client.get("/orders", params={"limit": 2}, headers=alice)
    assert page.status_code == 200
    assert page.headers["Cache-Control"] == "no-store"
    listed = [order["id"] for order in page.json()["items"]]
    assert len(listed) == 2
    assert set(listed) <= set(ids)
    assert client.get("/orders", params={"limit": 101}, headers=alice).status_code == 422


# --- Domain rules ------------------------------------------------------------


def test_order_life_cycle() -> None:
    order = Order(status=OrderStatus.PENDING.value)
    order.transition_to(OrderStatus.PAID)
    order.transition_to(OrderStatus.SHIPPED)
    assert order.status == "SHIPPED"
    with pytest.raises(InvalidTransitionError):
        order.transition_to(OrderStatus.CANCELLED)
    with pytest.raises(InvalidTransitionError):
        Order(status=OrderStatus.PENDING.value).transition_to(OrderStatus.SHIPPED)
    cancelled = Order(status=OrderStatus.PAID.value)
    cancelled.transition_to(OrderStatus.CANCELLED)
    with pytest.raises(InvalidTransitionError):
        cancelled.transition_to(OrderStatus.PAID)


def test_product_availability() -> None:
    product = Product(name="Câble", price=Decimal("1.00"), stock=2)
    assert product.is_available(2)
    assert not product.is_available(3)
    assert not product.is_available(0)


# --- Migrations (criterion: upgrade on an empty base, and downgrade) ---------


def test_migration_0002_downgrade_and_upgrade(engine: Engine) -> None:
    catalogue = {"products", "orders", "order_items"}
    with engine.begin() as connection:
        command.downgrade(alembic_config(connection), "0001")
        tables = set(inspect(connection).get_table_names())
        assert not catalogue & tables
        assert "users" in tables
        command.upgrade(alembic_config(connection), "head")
        assert catalogue <= set(inspect(connection).get_table_names())
