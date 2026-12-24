BEGIN;

-- 1. One subscription per account
CREATE TABLE IF NOT EXISTS public.account_subscriptions (
    account_id TEXT PRIMARY KEY,
    plan TEXT NOT NULL
        CHECK (plan IN ('basic', 'pro', 'business')),
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'expired')),
    starts_at TIMESTAMPTZ NOT NULL,
    current_period_start TIMESTAMPTZ NOT NULL,
    current_period_end TIMESTAMPTZ NOT NULL,
    activation_bonus_granted BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT account_subscription_period_check
        CHECK (current_period_end > current_period_start)
);

-- 2. Preserve subscription lifecycle history
CREATE TABLE IF NOT EXISTS public.subscription_history (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    account_id TEXT NOT NULL,
    event_type TEXT NOT NULL
        CHECK (event_type IN ('activated', 'renewed', 'plan_changed', 'expired')),
    previous_plan TEXT,
    new_plan TEXT,
    period_start TIMESTAMPTZ,
    period_end TIMESTAMPTZ,
    razorpay_order_id TEXT,
    razorpay_payment_id TEXT,
    amount_paise BIGINT,
    currency TEXT NOT NULL DEFAULT 'INR',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_subscription_history_account_created
ON public.subscription_history (account_id, created_at DESC);

-- 3. Durable account-level usage by subscription period
CREATE TABLE IF NOT EXISTS public.account_usage_periods (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    account_id TEXT NOT NULL,
    period_start TIMESTAMPTZ NOT NULL,
    period_end TIMESTAMPTZ NOT NULL,
    used_count BIGINT NOT NULL DEFAULT 0
        CHECK (used_count >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT account_usage_period_unique
        UNIQUE (account_id, period_start),
    CONSTRAINT account_usage_period_check
        CHECK (period_end > period_start)
);

-- 4. Extend existing payment orders for account-level payments.
-- Existing client-level records remain supported.
ALTER TABLE IF EXISTS public.payment_orders
    ALTER COLUMN client_id DROP NOT NULL;

ALTER TABLE IF EXISTS public.payment_orders
    ADD COLUMN IF NOT EXISTS account_id TEXT;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'payment_orders_owner_check'
          AND conrelid = 'public.payment_orders'::regclass
    ) THEN
        ALTER TABLE public.payment_orders
        ADD CONSTRAINT payment_orders_owner_check
        CHECK (
            (client_id IS NOT NULL AND account_id IS NULL)
            OR
            (client_id IS NULL AND account_id IS NOT NULL)
        );
    END IF;
END $$;

-- 5. Extend captured payment history without deleting old records.
ALTER TABLE IF EXISTS public.payment
    ALTER COLUMN client_id DROP NOT NULL;

ALTER TABLE IF EXISTS public.payment
    ADD COLUMN IF NOT EXISTS account_id TEXT;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'payment_owner_check'
          AND conrelid = 'public.payment'::regclass
    ) THEN
        ALTER TABLE public.payment
        ADD CONSTRAINT payment_owner_check
        CHECK (
            (client_id IS NOT NULL AND account_id IS NULL)
            OR
            (client_id IS NULL AND account_id IS NOT NULL)
        );
    END IF;
END $$;

COMMIT;
