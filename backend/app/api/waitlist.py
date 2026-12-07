from datetime import UTC, datetime

import psycopg
from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.schemas.waitlist import WaitlistCreateRequest, WaitlistCreateResponse
from app.services.usage_limits import (
    ClientIpResolutionError,
    UsageLimitExceeded,
    UsageLimitStoreUnavailable,
    reserve_waitlist_submission,
    source_ip,
)


router = APIRouter(prefix="/waitlist", tags=["waitlist"])
GENERIC_SUCCESS = "Thanks for your interest. Your signup has been recorded if it was eligible."


def ensure_waitlist_store() -> None:
    settings = get_settings()
    if settings.waitlist_database_url is None:
        raise RuntimeError("WAITLIST_DATABASE_URL is not configured.")
    with psycopg.connect(
        settings.waitlist_database_url.get_secret_value(),
        connect_timeout=settings.limiter_connect_timeout_seconds,
    ) as connection:
        connection.execute("SELECT set_config('statement_timeout', '3000ms', true)")
        connection.execute("SELECT set_config('lock_timeout', '1000ms', true)")
        connection.execute("SELECT email_normalized FROM waitlist_signups LIMIT 0")


@router.post("", response_model=WaitlistCreateResponse)
def submit_waitlist_signup(
    request: WaitlistCreateRequest,
    http_request: Request,
) -> WaitlistCreateResponse | JSONResponse:
    # A filled honeypot is treated like a successful submission so bots do not learn
    # which field triggered rejection. Do not store or log its contents.
    if request.website:
        return WaitlistCreateResponse(message=GENERIC_SUCCESS)

    settings = get_settings()
    if not settings.waitlist_database_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "waitlist_unavailable", "message": "Waitlist signups are unavailable right now. Please try again later."},
        )

    if settings.production:
        try:
            reserve_waitlist_submission(source_ip(http_request, settings), settings)
        except UsageLimitExceeded as error:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                headers={"Retry-After": str(error.retry_after)},
                content={"detail": {"code": "waitlist_rate_limited", "message": error.message}},
            )
        except (UsageLimitStoreUnavailable, ClientIpResolutionError):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={"code": "waitlist_unavailable", "message": "Waitlist signups are unavailable right now. Please try again later."},
            ) from None

    normalized_email = str(request.email).strip().casefold()
    consented_at = datetime.now(UTC)
    connection_string = settings.waitlist_database_url.get_secret_value()
    try:
        with psycopg.connect(
            connection_string,
            connect_timeout=settings.limiter_connect_timeout_seconds,
        ) as connection:
            connection.execute("SELECT set_config('statement_timeout', '3000ms', true)")
            connection.execute("SELECT set_config('lock_timeout', '1000ms', true)")
            connection.execute(
                """
                INSERT INTO waitlist_signups (email_normalized, created_at, consented_at, consent_version)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (email_normalized) DO UPDATE
                SET consented_at = EXCLUDED.consented_at,
                    consent_version = EXCLUDED.consent_version
                """,
                (normalized_email, consented_at, consented_at, settings.waitlist_consent_version),
            )
    except Exception as error:
        # Never include submitted addresses, connection strings, or database internals
        # in a response. The exception is intentionally not logged here.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "waitlist_unavailable", "message": "Waitlist signups are unavailable right now. Please try again later."},
        ) from error

    return WaitlistCreateResponse(message=GENERIC_SUCCESS)
