# Backend

The FastAPI backend validates and runs bounded investigations against the synthetic SQLite analytics dataset. For the complete clean setup and two-terminal walkthrough, see the [repository README](../README.md).

## Setup and run

From the repository root:

```powershell
uv sync --project backend
Copy-Item backend\.env.example backend\.env
```

Set `OPENAI_API_KEY` in `backend\.env`, seed the demo data, and start the API:

```powershell
uv run --project backend --directory backend python -m app.data.seed
uv run --project backend uvicorn app.main:app --app-dir backend --reload
```

The API listens at `http://127.0.0.1:8000`. `GET /health` reports provider readiness without revealing credentials; `GET /catalog` describes the approved metric and table; `POST /runs` starts an investigation; `GET /runs/{id}` reloads it.

The optional waitlist endpoint is `POST /waitlist`. Configure `WAITLIST_DATABASE_URL` with the managed PostgreSQL connection string and apply `migrations/001_waitlist.sql` before use. It requires a valid email and explicit `consent: true`, normalizes addresses for deduplication, and returns the same generic success message for new and repeated submissions. A filled `website` honeypot is silently treated as a generic success. Do not grant the frontend or public routes direct database access.

In local development, run metadata defaults to the separate SQLite file. In production (`APP_ENV=production`), it is stored in managed PostgreSQL via `RUN_METADATA_DATABASE_URL`; apply `migrations/003_postgres_run_metadata.sql`. Shared limits use `LIMITER_DATABASE_URL`; apply `migrations/002_shared_usage_limits.sql`. Production startup fails if any required database or migration is unavailable. Full hosting, secret, migration/role, proxy-trust, quota, recovery, and release guidance is in [`docs/deployment.md`](../docs/deployment.md).

## Settings

Settings are read from `backend/.env`. See [`.env.example`](.env.example) for all available options. The analytics and metadata databases are separate in local mode. Relative SQLite paths are resolved from `backend/`. The query timeout defaults to 5 seconds (greater than 0 through 60); the result cap defaults to 100 rows (1 through 1,000). In production, run metadata uses PostgreSQL instead of SQLite.

The seed command is repeatable and rebuilds the `monthly_sales` table with 54 synthetic rows for all nine South African provinces, in whole ZAR, across January–June 2025. It replaces only the synthetic analytics table and does not clear saved run metadata. Never commit `.env` files or SQLite databases.

## Safety and failure behavior

The analytics query path accepts a single approved `SELECT`, uses bound filter parameters, opens SQLite in read-only mode, and independently enforces read-only behavior with SQLite settings and an authorizer. Time, row, result-shape, plan-step, tool-call, and retry limits are enforced in application code. Provider errors, invalid tool calls, rejected SQL, missing data, and exhausted retries remain explicit failed or clarification states; they must not be presented as successful reports.

## Tests

From the repository root:

```powershell
uv run --project backend --directory backend pytest
```
