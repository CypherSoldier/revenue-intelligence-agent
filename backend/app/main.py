from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.config import get_settings
from app.api.runs import router as runs_router
from app.api.waitlist import ensure_waitlist_store, router as waitlist_router
from app.data.catalog import get_catalog
from app.database.run_store import initialize_run_store as initialize_sqlite_run_store
from app.database.postgres_run_store import initialize_run_store as initialize_postgres_run_store
from app.providers.errors import ModelProviderError, ProviderConfigurationError
from app.providers.factory import close_model_providers, validate_provider_configuration
from app.schemas.catalog import DataCatalog
from app.services.usage_limits import ensure_limit_store


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    settings.validate_for_startup()
    validate_provider_configuration(settings)
    if settings.production or (
        settings.run_metadata_database_url is not None
        and bool(settings.run_metadata_database_url.get_secret_value().strip())
    ):
        initialize_postgres_run_store()
    else:
        initialize_sqlite_run_store()
    if settings.production:
        ensure_limit_store(settings)
        ensure_waitlist_store()
    try:
        yield
    finally:
        close_model_providers()

app = FastAPI(
    title="Revenue Investigation Agent",
    version="0.1.0",
    lifespan=lifespan,
)

settings = get_settings()
origins = settings.cors_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
    expose_headers=["Retry-After"],
    max_age=600,
)

if settings.production:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_host_list)

app.include_router(runs_router)
app.include_router(waitlist_router)


@app.exception_handler(ModelProviderError)
async def model_provider_error_handler(
    _request: Request, error: ModelProviderError
) -> JSONResponse:
    if get_settings().production:
        return JSONResponse(
            status_code=error.http_status or (503 if error.retryable else 502),
            content={"detail": {"code": "model_unavailable", "message": "The investigation could not be completed. Please try again later."}},
        )
    return JSONResponse(
        status_code=(
            503
            if error.retryable or isinstance(error, ProviderConfigurationError)
            else 502
        ),
        content={
            "detail": {
                "code": error.code,
                "message": error.message,
                "provider": error.provider,
                "retryable": error.retryable,
            }
        },
    )


@app.exception_handler(RequestValidationError)
async def request_validation_error_handler(
    _request: Request, error: RequestValidationError
) -> JSONResponse:
    if get_settings().production:
        return JSONResponse(
            status_code=422,
            content={"detail": {"code": "invalid_request", "message": "The request was invalid. Check the fields and try again."}},
        )
    return JSONResponse(status_code=422, content={"detail": jsonable_encoder(error.errors())})


@app.exception_handler(Exception)
async def unexpected_error_handler(_request: Request, _error: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"detail": {"code": "internal_error", "message": "The service could not complete the request."}},
    )


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if get_settings().production:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response

@app.get("/health", tags=["health"])
def health() -> dict[str, str | bool]:
    settings = get_settings()
    return {
        "status": "ok",
        "model_provider": settings.llm_provider,
        "model": settings.openai_model,
        "model_configured": settings.openai_configured,
    }


@app.get("/catalog", tags=["analytics"], response_model=DataCatalog)
def catalog() -> DataCatalog:
    return get_catalog()
