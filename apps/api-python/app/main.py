"""FastAPI application of SecureShop."""

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app import auth, catalog, orders

PRIVATE_PREFIXES = ("/auth", "/orders")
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


def create_app() -> FastAPI:
    app = FastAPI(title="SecureShop API", version="0.1.0")
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.middleware("http")(_no_store_on_private_routes)
    app.include_router(auth.router)
    app.include_router(catalog.router)
    app.include_router(orders.router)
    return app


app = create_app()
