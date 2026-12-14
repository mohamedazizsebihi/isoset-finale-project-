"""Customer orders (APP-002): a customer only ever reaches their own orders (M7)."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import Order, OrderItem, OrderStatus, Product, User, get_session
from app.events import Event, EventPublisher, EventType, get_event_publisher

MAX_LINES = 50
MAX_QUANTITY = 100
MAX_PAGE_SIZE = 100

ORDER_NOT_FOUND = "Order not found"
PRODUCT_NOT_FOUND = "Product not found"
INSUFFICIENT_STOCK = "Insufficient stock"


# --- Schemas -----------------------------------------------------------------


class OrderLineIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: uuid.UUID
    quantity: int = Field(ge=1, le=MAX_QUANTITY)


class OrderIn(BaseModel):
    """Only products and quantities: prices and total are computed by the server."""

    model_config = ConfigDict(extra="forbid")

    items: list[OrderLineIn] = Field(min_length=1, max_length=MAX_LINES)

    @field_validator("items")
    @classmethod
    def _one_line_per_product(cls, items: list[OrderLineIn]) -> list[OrderLineIn]:
        if len({item.product_id for item in items}) != len(items):
            raise ValueError("each product may appear only once")
        return items


class OrderLineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: uuid.UUID
    quantity: int
    unit_price: Decimal


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: OrderStatus
    total: Decimal
    created_at: datetime
    items: list[OrderLineOut]


class OrderPage(BaseModel):
    items: list[OrderOut]
    limit: int
    offset: int


# --- Service -----------------------------------------------------------------


class OrderNotFoundError(Exception):
    pass


class ProductNotFoundError(Exception):
    pass


class InsufficientStockError(Exception):
    pass


class OrderService:
    def __init__(self, session: Session, publisher: EventPublisher) -> None:
        self._session = session
        self._publisher = publisher

    def create_order(self, user: User, lines: list[tuple[uuid.UUID, int]]) -> Order:
        """Reserve the stock and create the order, all or nothing."""
        order = Order(user_id=user.id, status=OrderStatus.PENDING.value)
        try:
            # Fixed order of the row locks: two concurrent orders cannot deadlock.
            for product_id, quantity in sorted(lines):
                # One atomic statement: no overselling between concurrent orders.
                price = self._session.execute(
                    update(Product)
                    .where(Product.id == product_id, Product.stock >= quantity)
                    .values(stock=Product.stock - quantity)
                    .returning(Product.price)
                    .execution_options(synchronize_session=False)
                ).scalar_one_or_none()
                if price is None:
                    if self._session.get(Product, product_id) is None:
                        raise ProductNotFoundError
                    raise InsufficientStockError
                order.items.append(
                    OrderItem(product_id=product_id, quantity=quantity, unit_price=price)
                )
            order.total = order.compute_total()
            self._session.add(order)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        self._publisher.publish(Event(EventType.ORDER_CREATED))
        return order

    def get_order(self, user: User, order_id: uuid.UUID) -> Order:
        # The owner is part of the query: another customer's order is simply not found.
        order = self._session.scalars(
            select(Order).where(Order.id == order_id, Order.user_id == user.id)
        ).one_or_none()
        if order is None:
            raise OrderNotFoundError
        return order

    def list_orders(self, user: User, limit: int, offset: int) -> list[Order]:
        return list(
            self._session.scalars(
                select(Order)
                .where(Order.user_id == user.id)
                .order_by(Order.created_at.desc(), Order.id)
                .limit(limit)
                .offset(offset)
            ).all()
        )


def get_order_service(
    session: Annotated[Session, Depends(get_session)],
    publisher: Annotated[EventPublisher, Depends(get_event_publisher)],
) -> OrderService:
    return OrderService(session, publisher)


# --- Routes ------------------------------------------------------------------

router = APIRouter(prefix="/orders", tags=["orders"])

ServiceDep = Annotated[OrderService, Depends(get_order_service)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_404_NOT_FOUND: {"description": PRODUCT_NOT_FOUND},
        status.HTTP_409_CONFLICT: {"description": INSUFFICIENT_STOCK},
    },
)
def create_order(body: OrderIn, user: CurrentUser, service: ServiceDep) -> OrderOut:
    lines = [(line.product_id, line.quantity) for line in body.items]
    try:
        order = service.create_order(user, lines)
    except ProductNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=PRODUCT_NOT_FOUND) from None
    except InsufficientStockError:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=INSUFFICIENT_STOCK) from None
    return OrderOut.model_validate(order)


@router.get("")
def list_orders(
    user: CurrentUser,
    service: ServiceDep,
    limit: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = 20,
    offset: Annotated[int, Query(ge=0, le=100_000)] = 0,
) -> OrderPage:
    orders = service.list_orders(user, limit, offset)
    return OrderPage(items=[OrderOut.model_validate(o) for o in orders], limit=limit, offset=offset)


@router.get("/{order_id}", responses={status.HTTP_404_NOT_FOUND: {"description": ORDER_NOT_FOUND}})
def get_order(order_id: uuid.UUID, user: CurrentUser, service: ServiceDep) -> OrderOut:
    try:
        return OrderOut.model_validate(service.get_order(user, order_id))
    except OrderNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=ORDER_NOT_FOUND) from None
