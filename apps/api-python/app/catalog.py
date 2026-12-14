"""Product catalogue: public reading, writing reserved to staff roles (APP-002)."""

import uuid
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.cache import LIST_ENTITY, PRODUCT_ENTITY, ProductCache, get_cache, product_key
from app.db import Product, get_session
from app.staff import AppRole, StaffPrincipal, require_roles

MAX_PRICE = Decimal("1000000")
MAX_STOCK = 1_000_000
MAX_PAGE_SIZE = 100
# Public catalogue, level 1: short shared cache (Cloudflare, Nginx proxy_cache). Level 2 is
# Redis (APP-008, app/cache.py); both answers carry the same headers.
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
CacheDep = Annotated[ProductCache, Depends(get_cache)]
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
    cache: CacheDep,
    response: Response,
    limit: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = 20,
    offset: Annotated[int, Query(ge=0, le=100_000)] = 0,
) -> ProductPage:
    response.headers["Cache-Control"] = PUBLIC_CACHE_CONTROL
    key = cache.page_key(limit, offset)
    page = cache.get(key, ProductPage, LIST_ENTITY)
    if page is not None:
        return page
    products = session.scalars(
        select(Product).order_by(Product.name, Product.id).limit(limit).offset(offset)
    ).all()
    total = session.scalar(select(func.count()).select_from(Product)) or 0
    page = ProductPage(
        items=[ProductOut.model_validate(p) for p in products],
        total=total,
        limit=limit,
        offset=offset,
    )
    cache.set(key, page)
    return page


@router.get("/{product_id}", responses={status.HTTP_404_NOT_FOUND: {"description": "Unknown"}})
def get_product(
    product_id: uuid.UUID, session: SessionDep, cache: CacheDep, response: Response
) -> ProductOut:
    key = product_key(product_id)
    cached = cache.get(key, ProductOut, PRODUCT_ENTITY)
    if cached is None:
        # A 404 raises here, before set(): unknown identifiers never reach Redis.
        cached = ProductOut.model_validate(_get_product(session, product_id))
        cache.set(key, cached)
    response.headers["Cache-Control"] = PUBLIC_CACHE_CONTROL
    return cached


@router.post("", status_code=status.HTTP_201_CREATED)
def create_product(
    body: ProductIn, session: SessionDep, cache: CacheDep, _: CatalogWriter
) -> ProductOut:
    product = Product(**body.model_dump())
    session.add(product)
    session.commit()
    # After the commit: invalidating before would let a read put the old list back.
    cache.invalidate()
    return ProductOut.model_validate(product)


@router.put("/{product_id}", responses={status.HTTP_404_NOT_FOUND: {"description": "Unknown"}})
def update_product(
    product_id: uuid.UUID, body: ProductIn, session: SessionDep, cache: CacheDep, _: CatalogWriter
) -> ProductOut:
    product = _get_product(session, product_id)
    for field, value in body.model_dump().items():
        setattr(product, field, value)
    session.commit()
    cache.invalidate(product_id)
    session.refresh(product)
    return ProductOut.model_validate(product)
