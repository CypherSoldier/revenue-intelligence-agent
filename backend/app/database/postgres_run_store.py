import json
from datetime import UTC, datetime
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.config import Settings, get_settings
from app.schemas.runs import RunResponse, RunStatus


def _connect(settings: Settings | None = None):
    settings = settings or get_settings()
    if settings.run_metadata_database_url is None:
        raise RuntimeError("RUN_METADATA_DATABASE_URL is not configured.")
    connection = psycopg.connect(
        settings.run_metadata_database_url.get_secret_value(),
        connect_timeout=settings.limiter_connect_timeout_seconds,
        row_factory=dict_row,
    )
    connection.execute("SELECT set_config('statement_timeout', '5000ms', true)")
    connection.execute("SELECT set_config('lock_timeout', '2000ms', true)")
    return connection


def initialize_run_store() -> None:
    """Check the managed schema exists; deployment migrations create it."""
    with _connect() as connection:
        connection.execute("SELECT id FROM analysis_runs LIMIT 0")


def create_run(question: str, run_id: UUID | None = None) -> RunResponse:
    run_id = run_id or uuid4()
    timestamp = datetime.now(UTC)
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO analysis_runs (id, question, status, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (run_id, question, RunStatus.QUEUED.value, timestamp, timestamp),
        )
    return RunResponse(
        id=run_id,
        question=question,
        status=RunStatus.QUEUED,
        created_at=timestamp,
        updated_at=timestamp,
    )


def save_run(run: RunResponse) -> RunResponse | None:
    with _connect() as connection:
        cursor = connection.execute(
            """
            UPDATE analysis_runs
            SET status = %s, updated_at = %s, plan_summary = %s, steps_json = %s,
                query_references_json = %s, evidence_references_json = %s,
                report_json = %s, failure_json = %s, clarification = %s,
                error_code = %s, error_message = %s
            WHERE id = %s
            """,
            (
                run.status.value,
                run.updated_at,
                run.plan_summary,
                Jsonb([item.model_dump(mode="json") for item in run.steps]),
                Jsonb([item.model_dump(mode="json") for item in run.query_references]),
                Jsonb([item.model_dump(mode="json") for item in run.evidence_references]),
                Jsonb(run.report.model_dump(mode="json")) if run.report else None,
                Jsonb(run.failure.model_dump(mode="json")) if run.failure else None,
                run.clarification,
                run.error_code,
                run.error_message,
                run.id,
            ),
        )
        if cursor.rowcount == 0:
            return None
    return run


def get_run(run_id: UUID) -> RunResponse | None:
    with _connect() as connection:
        row = connection.execute(
            """
            SELECT id, question, status, created_at, updated_at, error_code,
                   error_message, plan_summary, steps_json, query_references_json,
                   evidence_references_json, report_json, failure_json, clarification
            FROM analysis_runs WHERE id = %s
            """,
            (run_id,),
        ).fetchone()
    if row is None:
        return None

    failure = _json_value(row["failure_json"])
    if failure is None and (row["error_code"] or row["error_message"]):
        failure = {
            "code": row["error_code"] or "run_failed",
            "message": row["error_message"] or "The run failed.",
            "retryable": False,
        }
    return RunResponse(
        id=row["id"],
        question=row["question"],
        status=row["status"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        plan_summary=row["plan_summary"],
        clarification=row["clarification"],
        steps=_json_value(row["steps_json"]) or [],
        query_references=_json_value(row["query_references_json"]) or [],
        evidence_references=_json_value(row["evidence_references_json"]) or [],
        report=_json_value(row["report_json"]),
        failure=failure,
        error_code=row["error_code"],
        error_message=row["error_message"],
    )


def delete_run(run_id: UUID) -> bool:
    with _connect() as connection:
        cursor = connection.execute(
            "DELETE FROM analysis_runs WHERE id = %s", (run_id,)
        )
        return cursor.rowcount > 0


def _json_value(value):
    if value is None:
        return None
    return json.loads(value) if isinstance(value, str) else value
