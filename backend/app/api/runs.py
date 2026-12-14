from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, status
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.schemas.runs import RunCreateRequest, RunResponse, RunStatus
from app.providers.errors import ProviderConfigurationError
from app.providers.factory import validate_provider_configuration
from app.services.run_service import create_run, delete_run as remove_run, get_run
from app.services.investigation_workflow import process_run
from app.services.usage_limits import (
    ClientIpResolutionError,
    UsageLimitExceeded,
    UsageLimitStoreUnavailable,
    release_model_budget,
    reserve_investigation,
    source_ip,
)
router = APIRouter(prefix="/runs", tags=["runs"])


@router.post("", response_model=RunResponse, status_code=status.HTTP_202_ACCEPTED)
def submit_run(
    request: RunCreateRequest,
    background_tasks: BackgroundTasks,
    http_request: Request,
) -> RunResponse | JSONResponse:
    settings = get_settings()
    return _queue_run(request.question, background_tasks, http_request, settings)


def _queue_run(question, background_tasks, http_request, settings):
    if not settings.investigations_enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "investigations_disabled", "message": "New investigations are temporarily unavailable. Please try again later."},
        )
    if len(question) > settings.max_question_length:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail={"code": "question_too_long", "message": f"Questions must be {settings.max_question_length} characters or fewer."},
        )
    try:
        validate_provider_configuration(require_credentials=True)
    except ProviderConfigurationError as error:
        if settings.production:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={"code": "model_unavailable", "message": "Investigations are temporarily unavailable. Please try again later."},
            ) from None
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": error.code,
                "message": error.message,
            },
        ) from error

    run_id = uuid4()
    reserved = settings.production
    if reserved:
        try:
            ip = source_ip(http_request, settings)
            reserve_investigation(run_id, ip, settings)
        except UsageLimitExceeded as error:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                headers={"Retry-After": str(error.retry_after)},
                content={"detail": {"code": "usage_limit_exceeded", "message": error.message}},
            )
        except (UsageLimitStoreUnavailable, ClientIpResolutionError):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={"code": "usage_controls_unavailable", "message": "Investigations are temporarily unavailable. Please try again later."},
            ) from None

    try:
        run = create_run(question, run_id=run_id)
    except Exception:
        if reserved:
            release_model_budget(run_id, settings)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "run_storage_unavailable", "message": "Investigations are temporarily unavailable. Please try again later."},
        ) from None
    background_tasks.add_task(process_run, run.id)
    return run


@router.post("/{run_id}/retry", response_model=RunResponse, status_code=status.HTTP_202_ACCEPTED)
def retry_run(
    run_id: UUID,
    background_tasks: BackgroundTasks,
    http_request: Request,
) -> RunResponse | JSONResponse:
    previous = get_run(run_id)
    if previous is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "run_not_found", "message": "No run exists with that ID."},
        )
    if previous.status != RunStatus.FAILED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "run_not_retryable", "message": "Only failed runs can be retried."},
        )
    return _queue_run(previous.question, background_tasks, http_request, get_settings())


@router.delete("/{run_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_saved_run(run_id: UUID) -> None:
    existing = get_run(run_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "run_not_found", "message": "No run exists with that ID."},
        )
    if existing.status not in {RunStatus.COMPLETED, RunStatus.NEEDS_INPUT, RunStatus.FAILED}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "run_in_progress", "message": "A run cannot be deleted while it is processing."},
        )
    if not remove_run(run_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "run_not_found", "message": "No run exists with that ID."},
        )


@router.get("/{run_id}", response_model=RunResponse)
def read_run(run_id: UUID) -> RunResponse:
    run = get_run(run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "run_not_found", "message": "No run exists with that ID."},
        )
    return run
