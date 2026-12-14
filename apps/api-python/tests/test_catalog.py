"""API tests of the catalogue (APP-002) on a real PostgreSQL."""

from collections.abc import Callable
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.db import Product
from app.seed import DEMO_PRODUCTS, seed_demo_catalog
from app.staff import (
    AppRole,
    DenyAllStaffAuthenticator,
    InvalidStaffTokenError,
    StaffPrincipal,
    get_staff_authenticator,
)
from tests.test_auth import bearer, register, token_for

STAFF_TOKEN = "fake-staff-token"  # opaque value: the fake authenticator below accepts it
VALID_PRODUCT = {"name": "Lampe USB", "description": "Pince", "price": "24.50", "stock": 12}


def add_products(factory: sessionmaker[Session], *specs: tuple[str, str, int]) -> list[Product]:
    with factory() as session:
        products = [Product(name=n, price=Decimal(p), stock=s) for n, p, s in specs]
        session.add_all(products)
        session.commit()
        return products


class FakeStaffAuthenticator:
    def __init__(self, roles: set[AppRole]) -> None:
        self.roles = frozenset(roles)

    def authenticate(self, token: str) -> StaffPrincipal:
        if token != STAFF_TOKEN:
            raise InvalidStaffTokenError
        return StaffPrincipal(object_id="00000000-0000-0000-0000-000000000001", roles=self.roles)


@pytest.fixture
def staff(client: TestClient) -> Callable[..., dict[str, str]]:
    """Simulate ID-008: accept STAFF_TOKEN with the given roles."""

    def as_roles(*roles: AppRole) -> dict[str, str]:
        authenticator = FakeStaffAuthenticator(set(roles))
        client.app.dependency_overrides[get_staff_authenticator] = lambda: authenticator
        return bearer(STAFF_TOKEN)

    return as_roles


# --- Public reading ----------------------------------------------------------


def test_list_is_public_sorted_paginated_and_cacheable(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    add_products(session_factory, ("Souris", "49.90", 5), ("Câble", "9.90", 3), ("Hub", "54.90", 1))

    first = client.get("/products", params={"limit": 2})
    assert first.status_code == 200
    body = first.json()
    assert [item["name"] for item in body["items"]] == ["Câble", "Hub"]
    assert body["total"] == 3
    assert body["items"][0]["price"] == "9.90"
    assert first.headers["Cache-Control"] == "public, max-age=60"

    second = client.get("/products", params={"limit": 2, "offset": 2}).json()
    assert [item["name"] for item in second["items"]] == ["Souris"]


def test_authenticated_request_is_never_cached(client: TestClient) -> None:
    response = client.get("/products", headers=bearer("any-token"))
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1}])
def test_pagination_is_bounded(client: TestClient, params: dict[str, int]) -> None:
    assert client.get("/products", params=params).status_code == 422


def test_get_one_product(client: TestClient, session_factory: sessionmaker[Session]) -> None:
    (product,) = add_products(session_factory, ("Câble", "9.90", 3))
    response = client.get(f"/products/{product.id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Câble"
    assert response.headers["Cache-Control"] == "public, max-age=60"

    missing = client.get("/products/00000000-0000-0000-0000-000000000000")
    assert missing.status_code == 404
    assert client.get("/products/not-a-uuid").status_code == 422


# --- Writing: refused by default (decision D10), roles once ID-008 is there ---


def test_writing_is_refused_by_default_even_to_a_customer(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    (product,) = add_products(session_factory, ("Câble", "9.90", 3))
    register(client)
    customer = bearer(token_for(client))

    for headers in ({}, customer, bearer(STAFF_TOKEN)):
        created = client.post("/products", json=VALID_PRODUCT, headers=headers)
        updated = client.put(f"/products/{product.id}", json=VALID_PRODUCT, headers=headers)
        assert created.status_code == 401
        assert updated.status_code == 401
        assert created.headers["WWW-Authenticate"] == "Bearer"

    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Product)) == 1
        assert session.get(Product, product.id).name == "Câble"


def test_deny_all_authenticator_rejects_every_token() -> None:
    with pytest.raises(InvalidStaffTokenError):
        DenyAllStaffAuthenticator().authenticate(STAFF_TOKEN)


@pytest.mark.parametrize("role", [AppRole.CATALOG_MANAGER, AppRole.ADMIN])
def test_catalog_roles_create_and_update(
    client: TestClient, staff: Callable[..., dict[str, str]], role: AppRole
) -> None:
    headers = staff(role)
    created = client.post("/products", json=VALID_PRODUCT, headers=headers)
    assert created.status_code == 201
    product = created.json()
    assert product["price"] == "24.50"
    assert created.headers["Cache-Control"] == "no-store"

    changes = {**VALID_PRODUCT, "price": "19.00", "stock": 0}
    updated = client.put(f"/products/{product['id']}", json=changes, headers=headers)
    assert updated.status_code == 200
    assert updated.json()["price"] == "19.00"
    assert updated.json()["stock"] == 0
    assert client.get(f"/products/{product['id']}").json()["price"] == "19.00"


def test_support_role_cannot_write(
    client: TestClient, staff: Callable[..., dict[str, str]]
) -> None:
    response = client.post("/products", json=VALID_PRODUCT, headers=staff(AppRole.SUPPORT))
    assert response.status_code == 403


def test_update_of_an_unknown_product(
    client: TestClient, staff: Callable[..., dict[str, str]]
) -> None:
    response = client.put(
        "/products/00000000-0000-0000-0000-000000000000",
        json=VALID_PRODUCT,
        headers=staff(AppRole.ADMIN),
    )
    assert response.status_code == 404


@pytest.mark.parametrize(
    "change",
    [
        {"price": "0"},
        {"price": "-1"},
        {"price": "1.999"},
        {"price": "1000001"},
        {"stock": -1},
        {"name": "   "},
        {"name": "x" * 201},
        {"owner": "someone"},
    ],
)
def test_invalid_products_are_rejected(
    client: TestClient, staff: Callable[..., dict[str, str]], change: dict[str, object]
) -> None:
    response = client.post(
        "/products", json={**VALID_PRODUCT, **change}, headers=staff(AppRole.ADMIN)
    )
    assert response.status_code == 422


# --- Demo data set -----------------------------------------------------------


def test_demo_catalog_can_be_loaded_twice(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    with session_factory() as session:
        assert seed_demo_catalog(session) == len(DEMO_PRODUCTS)
        assert seed_demo_catalog(session) == 0
    assert client.get("/products").json()["total"] == len(DEMO_PRODUCTS)
