CREATE TABLE IF NOT EXISTS public.api_rate_limit_events (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    api_key_hash TEXT NOT NULL,
    requested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT api_rate_limit_events_hash_check
        CHECK (api_key_hash ~ '^[0-9a-f]{64}$')
);

CREATE INDEX IF NOT EXISTS idx_api_rate_limit_events_key_time
    ON public.api_rate_limit_events (api_key_hash, requested_at DESC);
