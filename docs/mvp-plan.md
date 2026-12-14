# Revenue Investigation Agent — MVP Plan

## Purpose

Build a small, credible demo that lets someone ask a revenue question and receive a concise answer supported by executed queries and visible evidence. The MVP should prove the core product loop—not imitate the entire production architecture in `design.md`.

The target experience is one analyst, one curated dataset, and one complete investigation from question to evidence-backed report. Keep the implementation replaceable and modular so successful parts can grow into the larger design.

## MVP promise

> Ask a question about the demo revenue data. Review what the agent investigated and the evidence behind its answer.

The demo will be explicit about its limits: it is not a general-purpose data analyst, does not establish causation, and does not send messages or change business data.

## First vertical slice

1. The user enters a question about revenue and submits it.
2. The agent interprets the comparison and creates a short, bounded plan.
3. The agent consults the demo metric definitions and approved schema.
4. It runs read-only queries against seeded sales data, validates the returned results, and may retry a failed step within a small fixed budget.
5. The UI displays the plan, step outcomes, relevant SQL, evidence, answer, and caveats.
6. If the input is ambiguous or the data cannot answer it, the agent says so rather than inventing a conclusion.

The user can start another investigation. Runs are stored locally so the current demo can be inspected and reloaded.

## Proposed minimum architecture

Use a small modular monolith:

| Part | MVP choice | Boundary to preserve |
|---|---|---|
| Web UI | React + TypeScript, single-page Vite app | Keep investigation and report views in separable features |
| API and orchestration | FastAPI with Pydantic models | Keep HTTP handlers separate from workflow and tool code |
| Agent | OpenAI API (`openai`) with structured tool calls | Keep provider-specific calls behind a small model adapter; Day 1 model and question decisions are in [mvp-day-1-decisions.md](./mvp-day-1-decisions.md) |
| Demo analytics data | Seeded SQLite database, opened read-only by the query tool | Put query execution behind a repository/tool interface that can later target PostgreSQL |
| Run metadata | Local SQLite tables for runs and step/evidence summaries | Keep metadata access separate from the analytics query connection |
| Runtime | One local API process; no queue or separate worker | Keep run execution callable as a service so it can later move to a worker |
| Delivery | Local development setup and seed command | Add containerized deployment when the demo workflow is stable |

No external Slack integration, hosted database, Redis, Celery, authentication system, or production deployment is required for this first slice. The model API key is supplied through local environment configuration, never committed or exposed to the browser. If model configuration is missing or a request fails, show a clear error; do not silently substitute a fabricated answer.

## Product and safety boundaries

- Support one curated revenue dataset and a small documented metric catalog.
- Keep a finite workflow plan, tool-call budget, query timeout, result-row limit, and retry limit.
- Only permit one read-only query per execution against explicitly approved tables/views.
- Enforce read-only access at the database connection as well as in query validation.
- Do not let the model choose database credentials, connection details, or arbitrary destinations.
- Do not execute generated SQL until it passes server-side policy checks.
- Show evidence and caveats alongside conclusions. Phrase observed contributors as associations, not proven causes.
- Do not expose hidden model reasoning; show the actionable plan, tool activity, SQL, results, and concise rationale.
- This is a local single-user demo, not a multi-user or production security boundary.

## Intentionally deferred

These remain candidates for later work if the MVP demonstrates value:

- PostgreSQL analytics and application stores with separate roles
- Background job queue, resumable runs, live progress events, and run-history management
- Authentication, authorization, and multi-user workspaces
- Slack preview and explicitly approved publishing
- Broader metrics, datasets, filters, and warehouse connectors
- Production deployment, observability, and operational controls
- Larger automated evaluation suite and quality/cost dashboards

Deferring a feature is not a claim that it is unnecessary in production. In particular, the demo's SQLite setup and single-user assumptions must not be carried into a production deployment unchanged.

## Build sequence after approval

1. **Foundation:** establish the frontend and FastAPI app, configuration validation, seeded demo dataset, and local run instructions.
2. **Safe analysis path:** add the metric/schema catalog, read-only SQL tool, policy limits, and focused tests for accepted and rejected queries.
3. **Agent workflow:** implement bounded interpretation, planning, tool execution, validation, retry/stop behavior, and evidence-backed report generation.
4. **Demo UI:** build the question form and a polished investigation/report view with clear loading, ambiguity, success, and failure states.
5. **Verification:** add representative golden questions and tests for SQL safety, evidence linkage, failure handling, and expected demo facts; verify the documented local setup from a clean state.

Keep each phase runnable and demonstrable. Avoid adding deferred infrastructure until a concrete MVP need justifies it.

## MVP acceptance criteria

- A new user can start the demo locally by following the README and can load the seeded dataset.
- A revenue-comparison question completes the full question → plan → bounded tool use → evidence-backed report flow.
- The UI shows the metric and periods used, the plan and step status, supporting result evidence, SQL, and relevant caveats.
- At least one ambiguous question prompts for clarification or reports the limitation instead of making up a period.
- Unsafe or over-budget SQL is rejected before execution; query errors and exhausted retries are visible failures, not successful-looking reports.
- Tests verify known answers against seeded facts and verify policy rejection and failure behavior.
- The MVP has no write path to the demo analytics data and performs no external publication.

## Product readiness: answers before hosting

These are grounded in the implemented MVP and distinguish current capability from recommendations for a client-ready product. The local setup and exact demo facts are documented in the [README](../README.md), [Day 1 data contract](./mvp-day-1-decisions.md), and [demo script](../demo/demo-script.md).

### 1. Who is the target audience?

**Initial user hypothesis:** business analysts, revenue operations (RevOps), sales operations, and finance/revenue leaders who need to investigate changes in revenue but do not want to write every query themselves. The likely initial buyer is a small or mid-sized team with a relational analytics source and agreed definitions for its revenue metrics.

The MVP demonstrates an analyst workflow; it does not yet validate a market segment, buyer, willingness to pay, or ROI. Its current dataset cannot answer customer-, product-, channel-, or transaction-level questions, so those should not be promised to prospects.

### 2. What questions are likely to be asked?

Prospects and users are likely to ask:

- **What does “revenue” mean here?** It must be defined and agreed with the client. The demo metric is net revenue after discounts, excluding tax, shipping, and refunds.
- **Can it tell me why revenue changed?** It can compare observed values and, when available, break them down by supported dimensions. A breakdown is not proof of cause. The demo data cannot establish causal drivers.
- **What data does it use, and can it connect to ours?** The demo uses only synthetic local SQLite data. Client database connectors and data onboarding are not implemented.
- **How can I verify an answer?** The UI shows the plan, executed SQL reference, returned evidence, and caveats. A report finding must cite evidence from the run.
- **What happens when the request or data is ambiguous or unsupported?** The run asks for clarification or reports the limitation rather than proceeding with an invented period or metric.
- **Can it change data or send reports?** No. Analytics queries are read-only; there is no external publishing integration.
- **Does the model receive business data?** In the current workflow, the configured OpenAI provider receives the question and catalog context; query results/evidence are also sent to it to produce the report. The demo contains synthetic data only. Before real client data is used, agree on provider terms, privacy, retention, and data-processing requirements and disclose this flow.
- **Is it production-ready or multi-user?** No. The MVP is a local, single-user demo and is not an authentication, tenant-isolation, or production-security boundary.

### 3. How does a revenue investigation work?

1. The user submits a natural-language question to the API.
2. The model interprets the metric, date period(s), and supported dimensions against the approved catalog. Missing context leads to a clarification; dates outside the dataset lead to an unsupported response.
3. The model proposes an inspectable plan of 1–6 steps. The server validates the plan before execution.
4. For each step, the model requests a read-only query. Server-side checks enforce the approved table/metric, bound parameters, read-only SQLite access, query timeout, and row limit. The current limits are at most 12 tool calls overall and one correction retry per step.
5. Validated rows become evidence records linked to the executed query. The model drafts the report from that evidence, and the UI presents the answer, plan, query references, evidence, and caveats. Failures remain failures; they are not turned into plausible-looking reports.

The implementation runs work using FastAPI in-process background tasks, not the durable queue/worker architecture in `design.md`. Hosting must not treat those tasks as resumable or reliable across process restarts.

### 4. What are the current limitations?

- **Data:** synthetic January–June 2025 figures only; 54 rows; whole ZAR; nine South African provinces; one aggregate monthly metric. No customer, product, order, channel, cost, or driver data. The figures are illustrative and are not estimates of actual provincial revenue.
- **Analysis:** one catalog metric, calendar periods, up to two periods per plan, and only catalog-approved dimensions. The output is descriptive and cannot establish causation.
- **Integration:** no CSV upload, client schema mapping, warehouse connector, or real client data support. Only the local SQLite demo dataset is wired in.
- **Operations:** local, single-user setup; no production hosting, authentication, authorization, tenant isolation, durable queue, operational monitoring, backup/retention policy, or production deployment controls.
- **Integrations and presentation:** no Slack publishing, report approval flow, interactive chart, or confidence score.
- **Model/data handling:** OpenAI is the implemented provider. The question and bounded query evidence are sent to the configured provider; real-data use needs an explicit privacy and vendor review.

### 5. What is the sample-data format, and how compatible is it with a client?

The sample is a seeded SQLite table named `monthly_sales`, not an uploadable CSV template. It has one row per month and South African province:

| Column | Type | Contract |
|---|---|---|
| `month_start` | ISO date text | First day of the calendar month |
| `province` | text | One of South Africa's nine provinces |
| `net_revenue_zar` | non-negative integer | Whole South African rand (ZAR), after discounts, excluding tax, shipping, and refunds |

`(month_start, province)` is the unique key. The 54 records cover January 1 through June 1, 2025. Because the data is synthetic and pre-seeded, it is compatible with the demo contract only; it is **not** plug-and-play with a client's business or schema.

Client compatibility would require onboarding and validation: map source fields to a canonical date, revenue definition, currency, and dimensions; reconcile totals against the client's trusted reporting; document fiscal calendar and treatment of discounts, taxes, shipping, refunds, and currency conversion; then expose only the approved fields to the agent. This mapping/import/connector process is future work.

### 6. Compared with `design.md`, what was excluded from the MVP?

| Designed capability | MVP status |
|---|---|
| PostgreSQL/warehouse analytics source and separate production roles | Replaced by a local seeded SQLite file; only the approved `monthly_sales` table is queried. |
| PostgreSQL application store | Replaced by a separate local SQLite run-metadata file. |
| Redis/Celery or equivalent durable worker queue | Not implemented; runs execute as in-process FastAPI background tasks. |
| Authentication, authorization, user identity, and tenant/workspace isolation | Not implemented in the investigation path. Existing starter auth code is not an access-control boundary. |
| Client data-source selection, schema inspection, and broader metrics/dimensions | One fixed metric catalog and one fixed synthetic dataset; no client connector or ingestion. |
| User-selected date/metric/filter controls | Natural-language question only; unsupported or ambiguous scope is stopped. |
| Multi-step dimensional analysis over rich business data | Bounded steps operate on one aggregate table with province as the only supported dimension. |
| Comparison chart/trend visualization, confidence score, and editable report | Text report, evidence, SQL references, and caveats only. |
| Slack preview, approval, and publishing | Not implemented; no external publishing. |
| Production evaluation dashboard, observability, and operational controls | Focused tests and local health/catalog endpoints only; production operations are not provided. |

These exclusions are intentional scope reductions, not capabilities to imply during sales. See `design.md` for the fuller proposed architecture and trust boundaries.

### 7. Are we selling a service or a package that a client installs? How would it use their database?

**Current answer:** neither is ready to sell as a production offering. The MVP is a locally run demonstration, not an installable client package or hosted multi-tenant service.

**Recommended next step:** run a guided, hosted pilot as a service rather than asking clients to install and operate this MVP. Keep the pilot limited to one client-approved dataset and a least-privilege, read-only analytics view or replica. Do not expose a client database publicly just to make the demo work. For a production design, prefer a customer-controlled connector/agent that initiates an encrypted outbound connection, or a customer-hosted deployment where network policy requires it. Offer self-hosting only when customer requirements justify the additional deployment and support burden.

Regardless of hosting model:

- The agent should connect only through a backend-controlled adapter; never expose database credentials or connection choices to the browser or model.
- Use a dedicated read-only database role restricted to approved views, plus server-side query policy, timeouts, row/result limits, and audit records.
- Keep run metadata in a separate application store from business data. The agent should have no business-data write path.
- Store credentials in a secrets manager, map and validate client metric semantics before enabling analysis, and establish retention/deletion rules for questions, results, and evidence.
- Tenant isolation, authentication/authorization, consent, network design, privacy review, and operational monitoring must be implemented and tested before real client data is connected.

The current SQLite repository and local metadata store are not client database connectors. Do not put a client connection string into the existing environment and assume the application is safe to host.

## Status and next gate

The MVP implementation is complete as a local demo. The next phase is a separate production-readiness and hosting project: choose the pilot/customer deployment model, implement identity and tenant boundaries, select hosted analytics and metadata stores, build a secure client data adapter and metric-mapping process, and add durable execution and operational controls. Hosting the current MVP as-is would contradict its single-user/local-demo assumptions.

## Post-MVP planning: product transition and public demo

The estimates below are planning ranges, not commitments. Assume one experienced full-time engineer, timely product decisions, use of managed hosting/services, and no major compliance certification or enterprise procurement. Add time for unfamiliar infrastructure, external security review, legal/privacy review, and customer approval. Workstreams can overlap with a larger team; client-specific data mapping and approval often cannot.

### Can database connectors and onboarding be added?

Yes, as an extension of the existing catalog/repository boundary, but this is more than changing a connection string. A practical first connector should target one source (for example, PostgreSQL) and one agreed client dataset:

1. Define a canonical data contract for dates, currency, metric semantics, dimensions, and supported grain.
2. Implement a backend-only connector using a secrets manager and a dedicated read-only role against client-approved views or a replica.
3. Keep source-specific SQL/dialect behavior behind a repository adapter; retain server-side table/column allowlists, parameter binding, query limits, and result validation for each connector.
4. Build an onboarding flow to configure the source, map its schema to the canonical contract, validate coverage/nulls/duplicates, and reconcile sample totals with the client's trusted reports.
5. Add connector-specific tests and a synthetic or sanitized fixture. Enable a client only after its mapping, access scope, and metric definition are reviewed.

The MVP has a fixed catalog and SQLite query implementation, so the repository interface is a useful seam, not a finished plug-in connector framework. Estimate **2–4 engineering weeks for one source connector and a manually supported first-client onboarding path**, after the deployment/security foundation exists. A polished self-serve onboarding workflow, multiple database vendors, warehouse-specific behavior, and ongoing schema-drift handling would likely add **4–10+ weeks**, depending on scope.

### Can the MVP grow into production RBAC and multi-user use?

The core investigation flow, Pydantic contracts, catalog, and query/repository separation can be retained. A complete redesign is not required, but the access-control boundary must be designed and applied across every API, record, query, and background task before real tenants are admitted. The current run endpoints have no user/tenant authorization, and adding login alone would not make data or saved runs isolated.

Plan for identity integration, tenant and role models, authorization checks on create/read/history operations, tenant-scoped persistence and database credentials, migration from SQLite, secure session/token handling, audit events, and tests for cross-tenant access denial. Estimate **3–6 weeks for a basic single-organization multi-user RBAC foundation** and **6–12+ weeks for robust SaaS tenant isolation and administration**, including test and review time. SSO, SCIM, custom roles, enterprise audit exports, and compliance controls are additional scope.

### Does the MVP support changing dates, products, or other data?

It supports only periods that fall within its seeded January–June 2025 coverage and the fixed `monthly_sales` schema. The date column is ISO text at monthly grain; the single metric is net revenue in ZAR; province is the only supported dimension. Different dates outside coverage are reported as unsupported; arbitrary date ranges, products, transaction-level data, additional metric types, currencies, and client schemas are not currently supported.

The code can be extended to new data by expanding the canonical catalog, source adapter, policy allowlists, plan/result validation, and tests together. Adding product data is not just adding a column: the grain, joins, product identifiers, missing values, metric definitions, privacy constraints, and questions the agent may answer all need to be specified. Allow roughly **1–3 weeks per additional well-defined dataset/metric family** for an initial implementation, excluding source onboarding and data-quality remediation.

### How much work is moving beyond a demo?

Operational work is material because the current runtime is a local single-user app with SQLite files and in-process background execution. A bounded hosted pilot with one approved data source, authentication, durable storage/execution, secrets management, monitoring, limits, backups, and release checks is roughly **8–16 weeks for one experienced engineer**, depending on source and security requirements. This assumes one team/client and no broad self-serve or enterprise controls.

The broader `design.md` scope—multiple users/workspaces, durable jobs and progress, production analytics and metadata stores, client connector/onboarding, Slack approval/publishing, richer UI, evaluations, observability, and operational/security controls—is more reasonably **4–8 months for a small team of 2–3 engineers**, with product, design, and security review support. For one engineer working sequentially, plan around **6–12 months**. These ranges include integration and hardening but not long customer procurement, legal review, certifications, or delays caused by client data access.

Indicative workstream sizing (some work can run in parallel):

| Workstream | Rough estimate |
|---|---:|
| Production architecture, deployment pipeline, managed databases, migrations, secrets, backups | 2–4 weeks |
| Authentication, authorization, roles, and tenant-scoped run access | 3–6 weeks basic; 6–12+ robust SaaS |
| Durable queue/worker, retries, status/progress, idempotency | 2–4 weeks |
| One connector and first-client mapping/reconciliation | 2–4 weeks after foundation |
| Monitoring, alerting, rate/cost limits, recovery, retention, operational runbooks | 2–4 weeks |
| Security/privacy review, threat remediation, load/failure testing, release hardening | 2–6+ weeks |
| Slack approval/publishing and audit trail, if still required | 1–3 weeks |

These are not additive calendar durations: a team can parallelize independent tasks, but identity/data access, architecture choices, customer access, and end-to-end testing create dependencies. A security or privacy review may also require changes and another review cycle.

### Is this ready for client presentations, marketing, or ads?

- **Client presentation:** Yes, as a clearly labeled synthetic-data prototype. Follow the demo script, describe what is real in the workflow, and be explicit that it does not connect to client data, prove causes, or represent a production service. Do not upload client data or promise a delivery date based on the demo alone.
- **Marketing:** It is reasonable to describe the concept and show screenshots or a recorded demo, with clear prototype/synthetic-data language and claims limited to verified features. Validate messaging and demand before presenting unsupported capabilities as available.
- **Paid ads or an unrestricted public demo:** Not yet recommended. There is no public-deployment hardening, access control, per-user quota/rate limiting, abuse protection, or production monitoring in the current app. A public form can consume the configured model API quota and create cost, availability, and misuse risks. Complete the hosted-demo checklist below first; for paid promotion, also ensure support/contact handling, privacy notice, terms, analytics consent where applicable, and a process for responding to user reports.

This is a product-readiness assessment, not legal advice. Review advertising claims and privacy terms for the jurisdictions and channels involved.

### What is the simplest safe way to host an interactive MVP demo?

For an invite-only or tightly limited demo using only synthetic data, use a managed Next.js frontend host and a managed Python/FastAPI backend host. The frontend calls the backend over HTTPS; the OpenAI key remains in backend-only secrets. The current backend stores analytics and run metadata in local SQLite files and uses in-process tasks, so a first deployment must use a single backend instance with persistent storage and must not autoscale or claim durable job execution. For more dependable hosted operation, move metadata to managed PostgreSQL and analytics to a managed database or a packaged read-only demo dataset before opening access more broadly.

Before sharing a public URL:

- Allow only the production frontend origin through CORS; use HTTPS and keep secrets out of frontend variables and client bundles.
- Add authentication or an access gate, per-user/IP request limits, maximum question size, model-spend caps/alerts, and a way to disable submissions.
- Keep synthetic data only; do not collect client credentials or accept uploads.
- Configure persistent, backed-up storage (or managed databases), health checks, error/latency monitoring, and a tested recovery/reseed procedure.
- Verify run history and data are not shared across users; with the current app, gate access to a small invited group because tenant isolation is absent.
- Test cold starts, provider failures, concurrent requests, and restart behavior; document that in-process runs may be interrupted by a restart.

For a quick, controlled preview, a single always-on backend instance with persistent volume and the existing SQLite files minimizes migration effort, but is a temporary demo arrangement. For an open or promoted demo, first add user/session isolation and usage controls, then move to managed persistent stores and durable execution. Hosting should be treated as a release task, not just uploading the frontend and backend.
