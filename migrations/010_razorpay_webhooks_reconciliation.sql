CREATE TABLE IF NOT EXISTS public.razorpay_webhook_events (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_id TEXT NOT NULL UNIQUE CHECK (length(trim(event_id)) > 0),
    event_type TEXT NOT NULL,
    razorpay_order_id TEXT,
    razorpay_payment_id TEXT,
    payment_status TEXT,
    amount_paise BIGINT CHECK (amount_paise IS NULL OR amount_paise >= 0),
    currency TEXT,
    event_payload JSONB NOT NULL,
    processing_status TEXT NOT NULL DEFAULT 'received'
        CHECK (processing_status IN ('received', 'processing', 'processed', 'ignored', 'failed')),
    attempt_count INTEGER NOT NULL DEFAULT 0 CHECK (attempt_count >= 0),
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at TIMESTAMPTZ,
    last_error TEXT
);

CREATE INDEX IF NOT EXISTS idx_razorpay_webhook_processing
    ON public.razorpay_webhook_events (processing_status, received_at);

CREATE INDEX IF NOT EXISTS idx_razorpay_webhook_order
    ON public.razorpay_webhook_events (razorpay_order_id);

CREATE TABLE IF NOT EXISTS public.payment_reconciliation_runs (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    gateway_mode TEXT NOT NULL DEFAULT 'test'
        CHECK (gateway_mode IN ('test', 'live')),
    run_status TEXT NOT NULL DEFAULT 'running'
        CHECK (run_status IN ('running', 'completed', 'failed')),
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,
    total_checked INTEGER NOT NULL DEFAULT 0 CHECK (total_checked >= 0),
    matched_count INTEGER NOT NULL DEFAULT 0 CHECK (matched_count >= 0),
    discrepancy_count INTEGER NOT NULL DEFAULT 0 CHECK (discrepancy_count >= 0),
    error_summary TEXT
);

CREATE TABLE IF NOT EXISTS public.payment_reconciliation_items (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id BIGINT NOT NULL
        REFERENCES public.payment_reconciliation_runs(id) ON DELETE RESTRICT,
    local_order_id BIGINT
        REFERENCES public.payment_orders(id) ON DELETE SET NULL,
    owner_type TEXT CHECK (owner_type IN ('client', 'account')),
    owner_id TEXT,
    razorpay_order_id TEXT NOT NULL,
    razorpay_payment_id TEXT,
    local_order_status TEXT,
    gateway_payment_status TEXT,
    local_amount_paise BIGINT,
    gateway_amount_paise BIGINT,
    local_currency TEXT,
    gateway_currency TEXT,
    result TEXT NOT NULL
        CHECK (result IN (
            'matched',
            'missing_gateway_payment',
            'missing_local_order',
            'status_mismatch',
            'amount_mismatch',
            'currency_mismatch',
            'error'
        )),
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (run_id, razorpay_order_id)
);

CREATE INDEX IF NOT EXISTS idx_reconciliation_items_run
    ON public.payment_reconciliation_items (run_id, result);