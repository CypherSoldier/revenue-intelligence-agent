-- Production run metadata. The local SQLite store remains the development default.
CREATE TABLE IF NOT EXISTS analysis_runs (
    id UUID PRIMARY KEY,
    question TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    error_code TEXT,
    error_message TEXT,
    clarification TEXT,
    plan_summary TEXT,
    steps_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    query_references_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    evidence_references_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    report_json JSONB,
    failure_json JSONB
);

CREATE INDEX IF NOT EXISTS analysis_runs_updated_at_idx
    ON analysis_runs (updated_at DESC);
