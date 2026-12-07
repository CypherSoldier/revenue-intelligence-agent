"""Shared, atomic usage reservations for public endpoints and model calls."""

from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
import hmac
import ipaddress
from typing import Iterable
from uuid import UUID

import psycopg
from fastapi import Request

from app.config import Settings, get_settings


class UsageLimitExceeded(Exception):
    def __init__(self, retry_after: int, message: str) -> None:
        self.retry_after = max(1, retry_after)
        self.message = message
        super().__init__(message)


class UsageLimitStoreUnavailable(Exception):
    pass


class ClientIpResolutionError(Exception):
    pass


@dataclass(frozen=True)
class LimitReservation:
    scope: str
    key: str
    maximum: int
    amount: int = 1
    message: str = "Too many requests. Please try again later."


def source_ip(request: Request, settings: Settings | None = None) -> str:
    settings = settings or get_settings()
    client = request.client
    if client is None:
        raise ClientIpResolutionError("Request has no network peer.")
    try:
        peer = ipaddress.ip_address(client.host)
        trusted_networks = [ipaddress.ip_network(cidr, strict=False) for cidr in settings.trusted_proxy_cidr_list]
    except ValueError as error:
        raise ClientIpResolutionError("Could not resolve the request network peer.") from error

    if not settings.production or not any(peer in network for network in trusted_networks):
        return peer.compressed

    forwarded_for = request.headers.get("x-forwarded-for")
    if not forwarded_for:
        raise ClientIpResolutionError("Trusted proxy omitted X-Forwarded-For.")
    try:
        chain = [ipaddress.ip_address(value.strip()) for value in forwarded_for.split(",")]
    except ValueError as error:
        raise ClientIpResolutionError("Trusted proxy sent an invalid forwarded address chain.") from error

    # Walk from the service inward, skipping configured proxies. This ignores
    # caller-supplied entries to the left of the last untrusted address.
    chain.append(peer)
    for address in reversed(chain):
        if any(address in network for network in trusted_networks):
            continue
        return address.compressed
    raise ClientIpResolutionError("Forwarded address chain contains no client address.")


def _window(settings: Settings, now: int | None = None) -> tuple[int, int]:
    now = now if now is not None else int(datetime.now(UTC).timestamp())
    size = settings.rate_limit_window_seconds
    return (now // size) * size, size - (now % size)


def _key_hash(scope: str, raw_key: str, settings: Settings) -> str:
    secret = settings.rate_limit_hash_secret
    if secret is None or not secret.get_secret_value():
        raise UsageLimitStoreUnavailable("Rate limit hash key is not configured.")
    digest = hmac.new(
        secret.get_secret_value().encode("utf-8"),
        f"{scope}:{raw_key}".encode("utf-8"),
        sha256,
    ).hexdigest()
    return digest


def _connect(settings: Settings):
    if settings.limiter_database_url is None or not settings.limiter_database_url.get_secret_value().strip():
        raise UsageLimitStoreUnavailable("Shared usage limit database is not configured.")
    connection = psycopg.connect(
        settings.limiter_database_url.get_secret_value(),
        connect_timeout=settings.limiter_connect_timeout_seconds,
    )
    connection.execute("SELECT set_config('statement_timeout', '3000ms', true)")
    connection.execute("SELECT set_config('lock_timeout', '1000ms', true)")
    return connection


def reserve_many(
    reservations: Iterable[LimitReservation],
    *,
    run_id: UUID | None = None,
    model_call_budget: int = 0,
    settings: Settings | None = None,
) -> None:
    """Reserve counters in one transaction; any exceeded limit rolls them all back."""
    settings = settings or get_settings()
    try:
        with _connect(settings) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT floor(extract(epoch from clock_timestamp()))::bigint")
                window_start, retry_after = _window(settings, cursor.fetchone()[0])
                cursor.execute(
                    "DELETE FROM model_call_reservations WHERE window_start < %s",
                    (window_start - 2 * 86_400,),
                )
                cursor.execute(
                    "DELETE FROM usage_limit_counters WHERE window_start < %s",
                    (window_start - 2 * 86_400,),
                )
                for reservation in reservations:
                    key_hash = _key_hash(reservation.scope, reservation.key, settings)
                    cursor.execute(
                        """
                        INSERT INTO usage_limit_counters (scope, key_hash, window_start, request_count)
                        VALUES (%s, %s, %s, 0)
                        ON CONFLICT (scope, key_hash, window_start) DO NOTHING
                        """,
                        (reservation.scope, key_hash, window_start),
                    )
                    cursor.execute(
                        """
                        UPDATE usage_limit_counters
                        SET request_count = request_count + %s
                        WHERE scope = %s AND key_hash = %s AND window_start = %s
                          AND request_count + %s <= %s
                        RETURNING request_count
                        """,
                        (
                            reservation.amount,
                            reservation.scope,
                            key_hash,
                            window_start,
                            reservation.amount,
                            reservation.maximum,
                        ),
                    )
                    if cursor.fetchone() is None:
                        raise UsageLimitExceeded(retry_after, reservation.message)

                if run_id is not None and model_call_budget:
                    scope = "model_calls:global"
                    key_hash = _key_hash(scope, "all", settings)
                    cursor.execute(
                        """
                        INSERT INTO usage_limit_counters (scope, key_hash, window_start, request_count)
                        VALUES (%s, %s, %s, 0)
                        ON CONFLICT (scope, key_hash, window_start) DO NOTHING
                        """,
                        (scope, key_hash, window_start),
                    )
                    cursor.execute(
                        """
                        UPDATE usage_limit_counters
                        SET request_count = request_count + %s
                        WHERE scope = %s AND key_hash = %s AND window_start = %s
                          AND request_count + %s <= %s
                        RETURNING request_count
                        """,
                        (
                            model_call_budget,
                            scope,
                            key_hash,
                            window_start,
                            model_call_budget,
                            settings.max_model_calls_per_window,
                        ),
                    )
                    if cursor.fetchone() is None:
                        raise UsageLimitExceeded(
                            retry_after,
                            "The demo has reached its model usage limit. Please try again after the current limit window.",
                        )
                    cursor.execute(
                        """
                        INSERT INTO model_call_reservations (run_id, window_start, reserved_calls, calls_used)
                        VALUES (%s, %s, %s, 0)
                        """,
                        (run_id, window_start, model_call_budget),
                    )
    except UsageLimitExceeded:
        raise
    except Exception as error:
        raise UsageLimitStoreUnavailable("Shared usage limit storage is unavailable.") from error


def reserve_investigation(run_id: UUID, ip: str, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    reserve_many(
        (
            LimitReservation(
                "investigation:ip",
                ip,
                settings.max_investigations_per_ip_per_window,
                message="You have reached the investigation limit for this network address. Try again after the current limit window.",
            ),
            LimitReservation(
                "investigation:global",
                "all",
                settings.max_investigations_per_window,
                message="The demo has reached its investigation limit. Please try again after the current limit window.",
            ),
        ),
        run_id=run_id,
        model_call_budget=settings.max_model_calls_per_investigation,
        settings=settings,
    )


def reserve_waitlist_submission(ip: str, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    reserve_many(
        (
            LimitReservation(
                "waitlist:ip",
                ip,
                settings.max_waitlist_submissions_per_ip_per_window,
                message="Too many signup attempts from this network address. Try again after the current limit window.",
            ),
            LimitReservation(
                "waitlist:global",
                "all",
                settings.max_waitlist_submissions_per_window,
                message="The waitlist is temporarily receiving too many requests. Please try again later.",
            ),
        ),
        settings=settings,
    )


def consume_model_call(run_id: UUID, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    try:
        with _connect(settings) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE model_call_reservations
                    SET calls_used = calls_used + 1
                    WHERE run_id = %s AND calls_used < reserved_calls
                    RETURNING calls_used
                    """,
                    (run_id,),
                )
                if cursor.fetchone() is None:
                    raise UsageLimitExceeded(
                        settings.rate_limit_window_seconds,
                        "This investigation reached its model call limit.",
                    )
    except UsageLimitExceeded:
        raise
    except Exception as error:
        raise UsageLimitStoreUnavailable("Shared usage limit storage is unavailable.") from error


def release_model_budget(run_id: UUID, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    try:
        with _connect(settings) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT window_start, reserved_calls, calls_used
                    FROM model_call_reservations WHERE run_id = %s FOR UPDATE
                    """,
                    (run_id,),
                )
                reservation = cursor.fetchone()
                if reservation is None:
                    return
                window_start, reserved_calls, calls_used = reservation
                unused = reserved_calls - calls_used
                if unused:
                    scope = "model_calls:global"
                    key_hash = _key_hash(scope, "all", settings)
                    cursor.execute(
                        """
                        UPDATE usage_limit_counters
                        SET request_count = GREATEST(0, request_count - %s)
                        WHERE scope = %s AND key_hash = %s AND window_start = %s
                        """,
                        (unused, scope, key_hash, window_start),
                    )
                cursor.execute("DELETE FROM model_call_reservations WHERE run_id = %s", (run_id,))
    except Exception:
        # Failure only leaves capacity reserved until the window is cleaned up;
        # never reduce usage without knowing what was actually consumed.
        return


def ensure_limit_store(settings: Settings | None = None) -> None:
    """Fail startup if the configured production shared store is unreachable or unmigrated."""
    settings = settings or get_settings()
    try:
        with _connect(settings) as connection:
            connection.execute("SELECT 1 FROM usage_limit_counters LIMIT 0")
            connection.execute("SELECT 1 FROM model_call_reservations LIMIT 0")
    except Exception as error:
        raise RuntimeError("Shared usage limit storage is unavailable or not migrated.") from error


