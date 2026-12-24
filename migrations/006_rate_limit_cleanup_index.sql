CREATE INDEX IF NOT EXISTS idx_api_rate_limit_events_requested_at
    ON public.api_rate_limit_events (requested_at ASC);
