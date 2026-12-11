BEGIN;
CREATE TABLE public_request_limits (
    visitor_hash TEXT NOT NULL,
    operation TEXT NOT NULL,
    window_seconds INTEGER NOT NULL,
    window_start BIGINT NOT NULL,
    requests INTEGER NOT NULL CHECK(requests > 0),
    expires_at BIGINT NOT NULL,
    PRIMARY KEY(visitor_hash, operation, window_seconds, window_start)
);
CREATE INDEX public_request_limits_expiry ON public_request_limits(expires_at);
REVOKE ALL ON public_request_limits FROM anon, authenticated;
COMMIT;
