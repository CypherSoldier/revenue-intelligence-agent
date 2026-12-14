# Frontend

This Next.js app is the local investigation workspace. It submits questions to the FastAPI backend and displays the plan, query references, validated evidence, report, caveats, and saved-run history.

See the [repository README](../README.md) for clean setup, seeding, troubleshooting, limitations, and the demo script.

The root route is the public prototype landing page; **Try the demo** opens `/demo`, which preserves the investigation workspace. `/privacy` and `/terms` contain owner-review draft disclosures. Set `NEXT_PUBLIC_CONTACT_EMAIL` in `frontend/.env.local` to show a real contact address; when unset, the UI clearly says it is not configured.

The waitlist submits to `POST /waitlist`. Configure `WAITLIST_DATABASE_URL` in the backend environment and apply `backend/migrations/001_waitlist.sql` before enabling signups. The schema stores normalized email, creation time, consent time, and consent version. The endpoint does not expose signup records. The owner must update the privacy notice with the selected managed PostgreSQL provider and review both policy pages before promotion. See [waitlist administration](../docs/waitlist-administration.md) for restricted export/deletion and retention steps.

## Run locally

From the repository root, start the backend first. Then configure and start the frontend:

```powershell
Copy-Item frontend\.env.example frontend\.env.local
pnpm --dir frontend install
pnpm --dir frontend dev
```

Open `http://localhost:3000`. Set `NEXT_PUBLIC_API_BASE_URL` in `frontend/.env.local` if the backend is not at `http://127.0.0.1:8000`. The model key belongs only in `backend/.env`.

## Build

```powershell
pnpm --dir frontend build
```

Run history IDs are saved in this browser's local storage; run contents are reloaded from the backend metadata store.
