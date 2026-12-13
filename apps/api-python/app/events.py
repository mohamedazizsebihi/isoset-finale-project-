"""Security events, with the same contract as collector-go (APP-004).

APP-001 only writes them to a structured log (decision D8); APP-005 adds the
non-blocking HTTP publisher to the collector. Events never carry personal data:
no e-mail, no IP address, no user identifier.
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Protocol

logger = logging.getLogger("secureshop.events")


class EventType(StrEnum):
    LOGIN_SUCCEEDED = "LoginSucceeded"
    LOGIN_FAILED = "LoginFailed"
    ORDER_CREATED = "OrderCreated"


@dataclass(frozen=True)
class Event:
    type: EventType
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def to_payload(self) -> dict[str, str]:
        return {
            "type": self.type.value,
            "occurred_at": self.occurred_at.isoformat().replace("+00:00", "Z"),
        }


class EventPublisher(Protocol):
    def publish(self, event: Event) -> None: ...


class LoggingEventPublisher:
    """Writes each event as one JSON line; never raises into the request."""

    def publish(self, event: Event) -> None:
        try:
            logger.info(json.dumps(event.to_payload()))
        except Exception:  # an event must never break a request
            logger.exception("event could not be written")


_default_publisher = LoggingEventPublisher()


def get_event_publisher() -> EventPublisher:
    return _default_publisher
