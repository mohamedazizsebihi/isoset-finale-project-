"""Kubernetes probes (APP-003).

Neither probe touches the database. Every pod shares the same PostgreSQL: a probe that
checked it would fail on all pods at once, the Service would be left without any target,
and a partial outage (orders unavailable) would become a total one (cascading failure,
review item I15). A database outage is reported by the ``api_db_up`` metric and the
ApiDatabaseDown alert instead, while routes that need the database answer 503.

Both handlers are ``async`` on purpose: they run on the event loop, not in the thread
pool. During a database outage the pool fills with requests waiting for a connection;
a synchronous probe would queue behind them, time out, and get the pod restarted for
nothing.
"""

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

# Internal endpoints: hidden from the public OpenAPI schema.
router = APIRouter(include_in_schema=False)

# A cache in front of the pod must never answer a probe in its place.
_NO_STORE = {"Cache-Control": "no-store"}


@router.get("/healthz")
async def healthz() -> JSONResponse:
    """Liveness: the process answers. Failing it gets the container restarted."""
    return JSONResponse({"status": "ok"}, headers=_NO_STORE)


@router.get("/readyz")
async def readyz(request: Request) -> JSONResponse:
    """Readiness: startup is complete (configuration loaded, metrics server listening).

    Failing it removes this pod from the Service until it passes again.
    """
    if not getattr(request.app.state, "ready", False):
        return JSONResponse(
            {"status": "starting"},
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            headers=_NO_STORE,
        )
    return JSONResponse({"status": "ready"}, headers=_NO_STORE)
