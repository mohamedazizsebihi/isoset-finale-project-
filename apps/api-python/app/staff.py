"""Staff access (support, catalog-manager, admin): refused by default until ID-008.

Staff members sign in with Microsoft Entra ID, not with the customer JWT. ID-008
validates those tokens and maps the application roles. Until then, decision D10
applies: every staff request is refused, and the catalogue comes from the demo
data set (app/seed.py). A customer token is never accepted here.
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Annotated, Protocol

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

STAFF_AUTH_REQUIRED = "Staff authentication required"
STAFF_ROLE_MISSING = "Insufficient role"


class AppRole(StrEnum):
    SUPPORT = "support"
    CATALOG_MANAGER = "catalog-manager"
    ADMIN = "admin"


@dataclass(frozen=True)
class StaffPrincipal:
    object_id: str
    roles: frozenset[AppRole]


class InvalidStaffTokenError(Exception):
    """The token is not a valid staff token."""


class StaffAuthenticator(Protocol):
    def authenticate(self, token: str) -> StaffPrincipal: ...


class DenyAllStaffAuthenticator:
    """Default until ID-008: no token is a valid staff token (decision D10)."""

    def authenticate(self, token: str) -> StaffPrincipal:
        raise InvalidStaffTokenError


_default_authenticator = DenyAllStaffAuthenticator()


def get_staff_authenticator() -> StaffAuthenticator:
    return _default_authenticator


_bearer = HTTPBearer(auto_error=False)


def require_roles(*roles: AppRole):
    """Dependency: a staff principal holding at least one of ``roles``."""
    allowed = frozenset(roles)

    def dependency(
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
        authenticator: Annotated[StaffAuthenticator, Depends(get_staff_authenticator)],
    ) -> StaffPrincipal:
        unauthorized = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=STAFF_AUTH_REQUIRED,
            headers={"WWW-Authenticate": "Bearer"},
        )
        if credentials is None:
            raise unauthorized
        try:
            principal = authenticator.authenticate(credentials.credentials)
        except InvalidStaffTokenError:
            raise unauthorized from None
        if not principal.roles & allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=STAFF_ROLE_MISSING)
        return principal

    return dependency
