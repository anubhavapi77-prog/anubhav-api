DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM public.client
        WHERE api_key IS NOT NULL
          AND api_key_hash IS NULL
    ) THEN
        RAISE EXCEPTION 'Unhashed plaintext keys found in public.client';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM public.api_key
        WHERE api_key IS NOT NULL
          AND api_key_hash IS NULL
    ) THEN
        RAISE EXCEPTION 'Unhashed plaintext keys found in public.api_key';
    END IF;
END $$;

UPDATE public.client
SET api_key = NULL
WHERE api_key IS NOT NULL
  AND api_key_hash IS NOT NULL;

UPDATE public.api_key
SET api_key = NULL
WHERE api_key IS NOT NULL
  AND api_key_hash IS NOT NULL;
