ALTER TABLE public.client
    ADD COLUMN IF NOT EXISTS api_key_hash TEXT;

ALTER TABLE public.api_key
    ADD COLUMN IF NOT EXISTS api_key_hash TEXT;

UPDATE public.client
SET api_key_hash = encode(extensions.digest(api_key, 'sha256'), 'hex')
WHERE api_key IS NOT NULL
  AND api_key_hash IS NULL;

UPDATE public.api_key
SET api_key_hash = encode(extensions.digest(api_key, 'sha256'), 'hex')
WHERE api_key IS NOT NULL
  AND api_key_hash IS NULL;

CREATE UNIQUE INDEX IF NOT EXISTS idx_client_api_key_hash_unique
    ON public.client (api_key_hash)
    WHERE api_key_hash IS NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS idx_api_key_api_key_hash_unique
    ON public.api_key (api_key_hash)
    WHERE api_key_hash IS NOT NULL;
