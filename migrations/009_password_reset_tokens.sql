BEGIN;

CREATE TABLE public.password_reset_tokens (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    account_id TEXT NOT NULL
        REFERENCES public.account_credentials(account_id)
        ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE
        CHECK (token_hash ~ '^[0-9a-f]{64}$'),
    expires_at TIMESTAMPTZ NOT NULL,
    used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_password_reset_tokens_account
    ON public.password_reset_tokens (account_id, created_at DESC);

CREATE INDEX idx_password_reset_tokens_expiry
    ON public.password_reset_tokens (expires_at)
    WHERE used_at IS NULL;

COMMIT;
