-- Apply with the restricted database owner role before deploying the waitlist API.
-- Email addresses are normalized by the API before insertion and are not enumerable
-- through any public endpoint.
CREATE TABLE IF NOT EXISTS waitlist_signups (
    email_normalized TEXT PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL,
    consented_at TIMESTAMPTZ NOT NULL,
    consent_version TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS waitlist_signups_created_at_idx
    ON waitlist_signups (created_at);
