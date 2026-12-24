BEGIN;

CREATE TABLE public.account_credentials (
    account_id TEXT PRIMARY KEY
        REFERENCES public.account(account_id) ON DELETE CASCADE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE public.account_sessions (
    session_id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL
        REFERENCES public.account_credentials(account_id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_account_sessions_active
    ON public.account_sessions (account_id, expires_at)
    WHERE revoked_at IS NULL;

COMMIT;
