CREATE TABLE IF NOT EXISTS public.payment_orders (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    client_id TEXT NOT NULL,
    plan TEXT NOT NULL,
    razorpay_order_id TEXT NOT NULL UNIQUE,
    amount_paise BIGINT NOT NULL CHECK (amount_paise > 0),
    currency TEXT NOT NULL DEFAULT 'INR',
    order_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (order_status IN ('pending', 'captured', 'failed', 'expired')),
    razorpay_payment_id TEXT UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT payment_orders_client_fk
        FOREIGN KEY (client_id)
        REFERENCES public.client(client_id)
        ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_payment_orders_client_created
    ON public.payment_orders (client_id, created_at DESC);
