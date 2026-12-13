"""Customer authentication: register, login, logout, current user (APP-001)."""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import User, get_session
from app.events import Event, EventPublisher, EventType, get_event_publisher
from app.security import (
    InvalidTokenError,
    burn_password_check,
    create_access_token,
    decode_access_token,
    hash_password,
    needs_rehash,
    verify_password,
)
from app.throttle import Clock, LoginThrottler, utc_now

# Upper bound keeps the cost of one argon2 check predictable (no oversized inputs).
PASSWORD_MAX_LENGTH = 128
PASSWORD_MIN_LENGTH = 12

INVALID_CREDENTIALS = "Invalid credentials"
INVALID_TOKEN = "Invalid or revoked token"  # noqa: S105 # nosec B105 - message, not a secret
TOO_MANY_ATTEMPTS = "Too many attempts, try again later"
REGISTRATION_ACCEPTED = "If this address can be used, the account has been created"


# --- Schemas -----------------------------------------------------------------


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 - OAuth 2 token type, not a secret
    expires_in: int


class MessageResponse(BaseModel):
    detail: str


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    created_at: datetime


def normalize_email(email: str) -> str:
    return email.strip().lower()


# --- Service -----------------------------------------------------------------


class LoginThrottledError(Exception):
    def __init__(self, retry_after: int) -> None:
        super().__init__(retry_after)
        self.retry_after = retry_after


class LoginFailedError(Exception):
    pass


class AuthService:
    def __init__(
        self,
        session: Session,
        settings: Settings,
        publisher: EventPublisher,
        clock: Clock = utc_now,
    ) -> None:
        self._session = session
        self._settings = settings
        self._publisher = publisher
        self._throttler = LoginThrottler(session, settings, clock)

    def _find_user(self, email: str) -> User | None:
        return self._session.scalars(select(User).where(User.email == email)).one_or_none()

    def register(self, email: str, password: str) -> None:
        """Create the account; an existing address is left untouched, with the same answer."""
        email = normalize_email(email)
        password_hash = hash_password(password)  # computed in both cases: same timing
        if self._find_user(email) is not None:
            return
        self._session.add(User(email=email, password_hash=password_hash))
        try:
            self._session.commit()
        except IntegrityError:  # registered concurrently: same answer as an existing address
            self._session.rollback()

    def login(self, email: str, password: str, client_ip: str) -> str:
        email = normalize_email(email)
        retry_after = self._throttler.retry_after(email, client_ip)
        if retry_after:
            self._publisher.publish(Event(EventType.LOGIN_FAILED))
            raise LoginThrottledError(retry_after)

        user = self._find_user(email)
        if user is None:
            burn_password_check(password)
            authenticated = False
        else:
            authenticated = verify_password(user.password_hash, password)

        if not authenticated or user is None:
            self._throttler.record_failure(email, client_ip)
            self._session.commit()
            self._publisher.publish(Event(EventType.LOGIN_FAILED))
            raise LoginFailedError

        if needs_rehash(user.password_hash):
            user.password_hash = hash_password(password)
        self._throttler.reset_email(email)
        self._session.commit()
        self._publisher.publish(Event(EventType.LOGIN_SUCCEEDED))
        return create_access_token(self._settings, user.id, user.token_version)

    def authenticate(self, token: str) -> User:
        """Return the token's user, or raise InvalidTokenError (forged, expired or revoked)."""
        claims = decode_access_token(self._settings, token)
        user = self._session.get(User, claims.user_id)
        # Read from the database on every request: revocation never depends on Redis (ADR-21).
        if user is None or user.token_version != claims.token_version:
            raise InvalidTokenError
        return user

    def revoke_tokens(self, user: User) -> None:
        """Invalidate every token already issued to this user."""
        self._session.execute(
            update(User)
            .where(User.id == user.id)
            .values(token_version=User.token_version + 1)
            .execution_options(synchronize_session=False)
        )
        self._session.commit()

    def change_password(self, user: User, current_password: str, new_password: str) -> bool:
        """Change the password and revoke existing tokens (decision D9: no endpoint yet)."""
        if not PASSWORD_MIN_LENGTH <= len(new_password) <= PASSWORD_MAX_LENGTH:
            return False
        if not verify_password(user.password_hash, current_password):
            return False
        self._session.execute(
            update(User)
            .where(User.id == user.id)
            .values(password_hash=hash_password(new_password), token_version=User.token_version + 1)
            .execution_options(synchronize_session=False)
        )
        self._session.commit()
        return True


# --- Dependencies ------------------------------------------------------------


def get_clock() -> Clock:
    return utc_now


SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_auth_service(
    session: Annotated[Session, Depends(get_session)],
    settings: SettingsDep,
    publisher: Annotated[EventPublisher, Depends(get_event_publisher)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> AuthService:
    return AuthService(session, settings, publisher, clock)


_bearer = HTTPBearer(auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> User:
    if credentials is None:
        raise _unauthorized(INVALID_TOKEN)
    try:
        return service.authenticate(credentials.credentials)
    except InvalidTokenError:
        raise _unauthorized(INVALID_TOKEN) from None


def client_ip(request: Request) -> str:
    # Behind Nginx and Traefik, uvicorn rewrites request.client from X-Forwarded-For
    # only for the proxies listed in --forwarded-allow-ips (see README).
    return request.client.host if request.client else "unknown"


# --- Routes ------------------------------------------------------------------

router = APIRouter(prefix="/auth", tags=["auth"])

ServiceDep = Annotated[AuthService, Depends(get_auth_service)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("/register", status_code=status.HTTP_202_ACCEPTED)
def register(body: RegisterRequest, service: ServiceDep) -> MessageResponse:
    service.register(body.email, body.password)
    return MessageResponse(detail=REGISTRATION_ACCEPTED)


@router.post(
    "/login",
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": MessageResponse},
        status.HTTP_429_TOO_MANY_REQUESTS: {"model": MessageResponse},
    },
)
def login(
    body: LoginRequest, request: Request, service: ServiceDep, settings: SettingsDep
) -> TokenResponse:
    try:
        token = service.login(body.email, body.password, client_ip(request))
    except LoginThrottledError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=TOO_MANY_ATTEMPTS,
            headers={"Retry-After": str(exc.retry_after)},
        ) from None
    except LoginFailedError:
        raise _unauthorized(INVALID_CREDENTIALS) from None
    return TokenResponse(access_token=token, expires_in=settings.access_token_ttl_seconds)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(user: CurrentUser, service: ServiceDep) -> Response:
    service.revoke_tokens(user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me")
def me(user: CurrentUser) -> UserResponse:
    return UserResponse(id=user.id, email=user.email, created_at=user.created_at)
