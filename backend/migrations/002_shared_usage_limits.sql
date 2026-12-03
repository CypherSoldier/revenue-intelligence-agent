-- Shared fixed-window counters. Keys are HMAC digests, never raw source IPs.
CREATE TABLE IF NOT EXISTS usage_limit_counters (
    scope TEXT NOT NULL,
    key_hash CHAR(64) NOT NULL,
    window_start BIGINT NOT NULL,
    request_count BIGINT NOT NULL CHECK (request_count >= 0),
    PRIMARY KEY (scope, key_hash, window_start)
);

-- A run reserves its maximum model-call allowance before the run row/task is made.
-- Actual calls consume the reservation; unused capacity is returned after completion.
CREATE TABLE IF NOT EXISTS model_call_reservations (
    run_id UUID PRIMARY KEY,
    window_start BIGINT NOT NULL,
    reserved_calls INTEGER NOT NULL CHECK (reserved_calls > 0),
    calls_used INTEGER NOT NULL DEFAULT 0 CHECK (calls_used >= 0),
    CHECK (calls_used <= reserved_calls)
);

CREATE INDEX IF NOT EXISTS model_call_reservations_window_idx
    ON model_call_reservations (window_start);
