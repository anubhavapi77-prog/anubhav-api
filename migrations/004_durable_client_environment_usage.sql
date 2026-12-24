CREATE TABLE IF NOT EXISTS public.client_usage_periods (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    client_id TEXT NOT NULL,
    period_start TIMESTAMPTZ NOT NULL,
    period_end TIMESTAMPTZ NOT NULL,
    used_count BIGINT NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT client_usage_period_client_fk
        FOREIGN KEY (client_id)
        REFERENCES public.client(client_id)
        ON DELETE RESTRICT,

    CONSTRAINT client_usage_period_unique
        UNIQUE (client_id, period_start),

    CONSTRAINT client_usage_period_window_check
        CHECK (period_end > period_start),

    CONSTRAINT client_usage_period_count_check
        CHECK (used_count >= 0)
);

CREATE TABLE IF NOT EXISTS public.environment_usage_periods (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    environment_key_hash TEXT NOT NULL,
    period_start TIMESTAMPTZ NOT NULL,
    period_end TIMESTAMPTZ NOT NULL,
    used_count BIGINT NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT environment_usage_hash_check
        CHECK (environment_key_hash ~ '^[0-9a-f]{64}$'),

    CONSTRAINT environment_usage_period_unique
        UNIQUE (environment_key_hash, period_start),

    CONSTRAINT environment_usage_period_window_check
        CHECK (period_end > period_start),

    CONSTRAINT environment_usage_period_count_check
        CHECK (used_count >= 0)
);
