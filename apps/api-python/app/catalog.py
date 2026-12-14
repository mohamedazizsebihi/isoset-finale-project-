"""Product catalogue: public reading, writing reserved to staff roles (APP-002)."""

import uuid
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import Product, get_session
from app.staff import AppRole, StaffPrincipal, require_roles

MAX_PRICE = Decimal("1000000")
MAX_STOCK = 1_000_000
MAX_PAGE_SIZE = 100
# Public catalogue: short shared cache (Cloudflare, Nginx). APP-008 adds Redis behind it.
PUBLIC_CACHE_CONTROL = "public, max-age=60"
PRODUCT_NOT_FOUND = "Product not found"

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class ProductIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    description: str = Field(default="", max_length=2000)
    price: Decimal = Field(gt=0, le=MAX_PRICE, max_digits=10, decimal_places=2)
    stock: int = Field(ge=0, le=MAX_STOCK)


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str
    price: Decimal
    stock: int


class ProductPage(BaseModel):
    items: list[ProductOut]
    total: int
    limit: int
    offset: int


router = APIRouter(prefix="/products", tags=["catalog"])

SessionDep = Annotated[Session, Depends(get_session)]
CatalogWriter = Annotated[
    StaffPrincipal, Depends(require_roles(AppRole.CATALOG_MANAGER, AppRole.ADMIN))
]


def _get_product(session: Session, product_id: uuid.UUID) -> Product:
    product = session.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=PRODUCT_NOT_FOUND)
    return product


@router.get("")
def list_products(
    session: SessionDep,
    response: Response,
    limit: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = 20,
    offset: Annotated[int, Query(ge=0, le=100_000)] = 0,
) -> ProductPage:
    products = session.scalars(
        select(Product).order_by(Product.name, Product.id).limit(limit).offset(offset)
    ).all()
    total = session.scalar(select(func.count()).select_from(Product)) or 0
    response.headers["Cache-Control"] = PUBLIC_CACHE_CONTROL
    return ProductPage(
        items=[ProductOut.model_validate(p) for p in products],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{product_id}", responses={status.HTTP_404_NOT_FOUND: {"description": "Unknown"}})
def get_product(product_id: uuid.UUID, session: SessionDep, response: Response) -> ProductOut:
    product = _get_product(session, product_id)
    response.headers["Cache-Control"] = PUBLIC_CACHE_CONTROL
    return ProductOut.model_validate(product)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_product(body: ProductIn, session: SessionDep, _: CatalogWriter) -> ProductOut:
    product = Product(**body.model_dump())
    session.add(product)
    session.commit()
    return ProductOut.model_validate(product)


@router.put("/{product_id}", responses={status.HTTP_404_NOT_FOUND: {"description": "Unknown"}})
def update_product(
    product_id: uuid.UUID, body: ProductIn, session: SessionDep, _: CatalogWriter
) -> ProductOut:
    product = _get_product(session, product_id)
    for field, value in body.model_dump().items():
        setattr(product, field, value)
    session.commit()
    session.refresh(product)
    return ProductOut.model_validate(product)
