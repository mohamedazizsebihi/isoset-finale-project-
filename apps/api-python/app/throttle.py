"""Progressive login slowdown, per e-mail and per client IP, stored in PostgreSQL.

After ``free_attempts`` failures in a row, each new failure locks the key for
``base * 2**n`` seconds (capped). The lock applies to unknown e-mails too, so that
it does not reveal whether an account exists. Counters start again from zero when
the last failure is older than ``reset_after`` seconds.
"""

import hashlib
import hmac
import math
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from sqlalchemy import case, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import LoginThrottle

Clock = Callable[[], datetime]
_MAX_EXPONENT = 30


def utc_now() -> datetime:
    return datetime.now(UTC)


class LoginThrottler:
    def __init__(self, session: Session, settings: Settings, clock: Clock = utc_now) -> None:
        self._session = session
        self._settings = settings
        self._clock = clock
        self._hmac_key = hmac.new(
            settings.jwt_secret.get_secret_value().encode(), b"login-throttle", hashlib.sha256
        ).digest()

    def _key(self, kind: str, value: str) -> str:
        return hmac.new(self._hmac_key, f"{kind}:{value}".encode(), hashlib.sha256).hexdigest()

    def _keys(self, email: str, client_ip: str) -> list[tuple[str, int]]:
        return [
            (self._key("email", email), self._settings.throttle_email_free_attempts),
            (self._key("ip", client_ip), self._settings.throttle_ip_free_attempts),
        ]

    def retry_after(self, email: str, client_ip: str) -> int:
        """Seconds to wait before the next attempt is allowed (0 when allowed)."""
        now = self._clock()
        keys = [key for key, _ in self._keys(email, client_ip)]
        locks = self._session.scalars(
            select(LoginThrottle.locked_until).where(
                LoginThrottle.key.in_(keys), LoginThrottle.locked_until > now
            )
        ).all()
        if not locks:
            return 0
        return max(1, math.ceil((max(locks) - now).total_seconds()))

    def record_failure(self, email: str, client_ip: str) -> None:
        now = self._clock()
        stale_before = now - timedelta(seconds=self._settings.throttle_reset_after_seconds)
        for key, free_attempts in self._keys(email, client_ip):
            # Atomic upsert: concurrent failures on several replicas all get counted.
            statement = (
                insert(LoginThrottle)
                .values(key=key, failures=1, last_failure_at=now, locked_until=None)
                .on_conflict_do_update(
                    index_elements=[LoginThrottle.key],
                    set_={
                        "failures": case(
                            (LoginThrottle.last_failure_at < stale_before, 1),
                            else_=LoginThrottle.failures + 1,
                        ),
                        "last_failure_at": now,
                    },
                )
                .returning(LoginThrottle.failures)
            )
            failures = self._session.execute(statement).scalar_one()
            if failures >= free_attempts:
                exponent = min(failures - free_attempts, _MAX_EXPONENT)
                delay = min(
                    self._settings.throttle_base_delay_seconds * 2**exponent,
                    self._settings.throttle_max_delay_seconds,
                )
                self._session.execute(
                    update(LoginThrottle)
                    .where(LoginThrottle.key == key)
                    .values(locked_until=now + timedelta(seconds=delay))
                )

    def reset_email(self, email: str) -> None:
        """Clear the e-mail counter after a successful login.

        The IP counter is kept: one valid account must not let an attacker reset
        the counter of the address it is stuffing credentials from.
        """
        self._session.execute(
            update(LoginThrottle)
            .where(LoginThrottle.key == self._key("email", email))
            .values(failures=0, locked_until=None)
        )
