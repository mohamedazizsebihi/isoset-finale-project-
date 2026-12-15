"""Configuration read from environment variables (prefix ``SECURESHOP_``)."""

from functools import lru_cache

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

MAX_ACCESS_TOKEN_TTL_SECONDS = 15 * 60
MIN_JWT_SECRET_BYTES = 32


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SECURESHOP_", extra="ignore")

    # Example: postgresql+psycopg://api:<password>@postgres:5432/secureshop (Kubernetes Secret).
    database_url: SecretStr
    # HS256 signing key, at least 32 bytes, injected from a Kubernetes Secret.
    jwt_secret: SecretStr
    jwt_issuer: str = "secureshop-api"
    jwt_audience: str = "secureshop-clients"
    access_token_ttl_seconds: int = Field(default=MAX_ACCESS_TOKEN_TTL_SECONDS, gt=0)

    # Progressive login slowdown, stored in PostgreSQL (see app/throttle.py).
    throttle_email_free_attempts: int = Field(default=5, ge=1)
    throttle_ip_free_attempts: int = Field(default=20, ge=1)
    throttle_base_delay_seconds: int = Field(default=1, ge=1)
    throttle_max_delay_seconds: int = Field(default=900, ge=1)
    throttle_reset_after_seconds: int = Field(default=3600, ge=1)

    # Prometheus metrics (APP-003): a dedicated port, never published by the Service that
    # the ingress targets. 0.0.0.0 so that Prometheus can reach the pod; access is limited
    # by the Service (K8S-001) and the NetworkPolicy (K8S-004). Port 0 picks a free port
    # (tests only).
    metrics_host: str = "0.0.0.0"  # noqa: S104  # nosec B104
    metrics_port: int = Field(default=9000, ge=0, le=65535)
    # Fail fast when PostgreSQL is unreachable: the client gets a 503 after 2 s instead of
    # waiting for the operating system's TCP timeout (more than a minute).
    db_connect_timeout_seconds: int = Field(default=2, ge=1, le=30)

    # Redis cache of the catalogue (APP-008). Unset: cache disabled, the API reads
    # PostgreSQL. Example: redis://api:<password>@redis:6379/0 (Kubernetes Secret, K8S-008).
    redis_url: SecretStr | None = None
    # Upper bound of the staleness of the catalogue when an invalidation is lost.
    cache_ttl_seconds: int = Field(default=120, ge=1, le=300)
    # Connection and command timeout: Redis answers in under a millisecond; past 100 ms it
    # is unwell, and PostgreSQL answers instead.
    redis_timeout_seconds: float = Field(default=0.1, gt=0, le=5)

    # Collector of security events (APP-005). Unset: events only go to the structured log.
    # Example: http://collector:8081 (Kubernetes Service, K8S-001). Only http and https are
    # accepted, so a wrong value (file://...) stops the pod at startup.
    collector_url: AnyHttpUrl | None = None
    # The collector answers in milliseconds; this delay only holds the sending thread,
    # never a client request.
    collector_timeout_seconds: float = Field(default=0.5, gt=0, le=5)
    # Bounded queue: when the collector is down, memory stays below a megabyte.
    event_queue_size: int = Field(default=1000, ge=1, le=100_000)

    @field_validator("access_token_ttl_seconds")
    @classmethod
    def _short_lived_tokens(cls, value: int) -> int:
        if value > MAX_ACCESS_TOKEN_TTL_SECONDS:
            raise ValueError(f"access tokens must live at most {MAX_ACCESS_TOKEN_TTL_SECONDS} s")
        return value

    @field_validator("jwt_secret")
    @classmethod
    def _strong_secret(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value().encode()) < MIN_JWT_SECRET_BYTES:
            raise ValueError(f"jwt_secret must be at least {MIN_JWT_SECRET_BYTES} bytes")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # values come from the environment
