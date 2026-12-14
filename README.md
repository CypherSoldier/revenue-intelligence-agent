# Revenue Investigation Agent

A local demo for asking questions about synthetic monthly revenue and reviewing the investigation plan, read-only SQL, result evidence, and caveats.

## Requirements

- Windows PowerShell (commands below use PowerShell syntax)
- Python 3.12 or newer and [`uv`](https://docs.astral.sh/uv/)
- Node.js and [`pnpm`](https://pnpm.io/)
- An OpenAI API key for investigations (health checks work without one)

## Clean setup

Run these commands from the repository root:

```powershell
uv sync --project backend
Copy-Item backend\.env.example backend\.env
```

Open `backend\.env` and set `OPENAI_API_KEY` to your key. The default model is configured by `OPENAI_MODEL`; `LLM_PROVIDER` defaults to `openai`. Keep the key in this backend-only file. Do not paste it into the browser or commit it.

Create or reset the synthetic January–June 2025 South African data (54 monthly-by-province rows in ZAR):

```powershell
uv run --project backend --directory backend python -m app.data.seed
```

Configure and install the frontend:

```powershell
Copy-Item frontend\.env.example frontend\.env.local
pnpm --dir frontend install
```

The public product page is served at `/`; **Try the demo** opens `/demo`, where the existing investigation experience remains available. The optional waitlist requires a managed PostgreSQL database: set `WAITLIST_DATABASE_URL` in `backend/.env` and apply [`backend/migrations/001_waitlist.sql`](backend/migrations/001_waitlist.sql) before accepting signups. Set `WAITLIST_CONSENT_VERSION` whenever the consent wording changes. Set `NEXT_PUBLIC_CONTACT_EMAIL` in `frontend/.env.local` to display the owner's real contact address; it remains visibly unconfigured when blank. Review the draft [privacy notice](frontend/app/privacy/page.tsx), [demo terms](frontend/app/terms/page.tsx), and [waitlist administration](docs/waitlist-administration.md) before promotion.

The default `NEXT_PUBLIC_API_BASE_URL` is `http://127.0.0.1:8000`. Change it in `frontend\.env.local` only if the API uses a different address.

## Run the app

Open two PowerShell terminals at the repository root.

Terminal 1, start the API:

```powershell
uv run --project backend uvicorn app.main:app --app-dir backend --reload
```

Terminal 2, start the frontend:

```powershell
pnpm --dir frontend dev
```

Open [http://localhost:3000](http://localhost:3000), then choose **Try the demo** to open the investigation workspace at `/demo`. Confirm its header reports **API online · OpenAI ready**, then follow [the demo script](demo/demo-script.md). The API health and metric catalog are available at [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) and [http://127.0.0.1:8000/catalog](http://127.0.0.1:8000/catalog).

## Verify changes

Run backend tests from the repository root:

```powershell
uv run --project backend --directory backend pytest
```

Build the frontend:

```powershell
pnpm --dir frontend build
```

## Configuration and local data

| Setting | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | unset | Server-side credential required to submit an investigation |
| `LLM_PROVIDER` | `openai` | Provider adapter selection |
| `OPENAI_MODEL` | `gpt-4.1-mini` | OpenAI model ID |
| `ANALYTICS_DB_PATH` | `backend/data/analytics.sqlite3` | Seeded synthetic revenue data |
| `RUN_METADATA_DB_PATH` | `backend/data/run-metadata.sqlite3` | Saved investigation runs |
| `QUERY_TIMEOUT_SECONDS` | `5` | Maximum database query time; allowed range is greater than 0 to 60 seconds |
| `QUERY_ROW_LIMIT` | `100` | Maximum result rows; allowed range is 1 to 1,000 |
| `NEXT_PUBLIC_API_BASE_URL` | `http://127.0.0.1:8000` | API address used by the browser |
| `APP_ENV` | `development` | Production enables required PostgreSQL stores, exact CORS/host rules, and shared limits |
| `WAITLIST_DATABASE_URL` | unset | Managed PostgreSQL connection for waitlist records |
| `LIMITER_DATABASE_URL` | unset | Shared PostgreSQL connection for usage limits |
| `RUN_METADATA_DATABASE_URL` | unset | Managed PostgreSQL connection for hosted run history |
| `INVESTIGATIONS_ENABLED` | `true` | Emergency switch for new investigations |

The backend reads its settings from `backend/.env`; the frontend reads its public API address from `frontend/.env.local`. SQLite files are local and ignored by Git. Re-running the seed command replaces the `monthly_sales` contents with the documented demo facts; it does not clear saved runs. To clear run history, stop the API and remove `backend/data/run-metadata.sqlite3`.

## Limited hosted demo

Read the [deployment checklist](docs/deployment.md) before configuring Vercel, Render, or managed PostgreSQL. Production mode requires persistent PostgreSQL for the waitlist, shared limits, and run metadata, exact HTTPS CORS origins, exact allowed API hosts, a strong limiter HMAC secret, and verified trusted proxy CIDRs. Apply migration `001` to the waitlist database, `002` to the shared limiter database, and `003` to the run-metadata database before deploying. Production startup fails if these stores or schemas are unavailable.

The backend uses shared atomic hourly windows by default: 10 investigations per source IP, 60 investigations globally, 14 possible model calls per investigation / 840 reserved model calls globally, 5 waitlist submissions per IP, and 500 waitlist submissions globally. `INVESTIGATIONS_ENABLED=false` is the emergency switch for new investigations; changing it requires an API service restart. The backend returns 429 with `Retry-After` when a limit is exceeded and fails closed with 503 if shared controls are unavailable. Review the default caps against current provider prices and quotas before opening the demo.

## Troubleshooting

- **OpenAI key missing:** the API can start and `/health` remains available, but submitting a run needs a non-empty `OPENAI_API_KEY` in `backend/.env`. Restart the API after changing the file.
- **API unavailable in the UI:** make sure the backend is running at the URL in `frontend/.env.local`. The API allows the default `http://localhost:3000` frontend origin.
- **No analytics database:** run the seed command from the repository root and check that `ANALYTICS_DB_PATH` points to the same file used by the API.
- **Port is already in use:** stop the process using port 8000 or 3000, or choose another port and update `NEXT_PUBLIC_API_BASE_URL` to match the API.
- **A run fails:** read the failure message shown in the report panel. Provider/network errors can be retried with a new investigation; rejected SQL and exhausted retries remain visible failures and do not produce a report.
- **Run history is missing:** the browser stores the latest ten run IDs in local storage; run records themselves are stored in the backend metadata database. Use the same browser and metadata file to reload them.

## Scope and limitations

- This is a local, single-user demo that uses synthetic data, not a production security boundary.
- The dataset covers January through June 2025, in whole South African rand (ZAR), across all nine provinces. Net revenue is after discounts and excludes tax, shipping, and refunds. All figures are synthetic and do not represent actual provincial revenue.
- Results support descriptive comparisons only. The data has no customer, product, or causal-driver detail and cannot explain why revenue changed.
- The query tool is read-only and restricted to the approved `monthly_sales` table, with a timeout, row cap, finite tool-call budget, and one correction retry per step.
- Local run history uses SQLite; the limited hosted configuration moves run metadata to PostgreSQL. There is no authentication, tenant isolation, external publishing, Slack integration, or real client data support.

See [the MVP plan](docs/mvp-plan.md), [the Day 1 data and question contract](docs/mvp-day-1-decisions.md), and [the delivery plan](docs/mvp-3-week-delivery-plan.md) for detailed acceptance criteria and known facts.
