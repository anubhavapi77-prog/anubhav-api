BEGIN;

DO $$
DECLARE
    target_table TEXT;
BEGIN
    FOREACH target_table IN ARRAY ARRAY[
        'account_subscriptions',
        'account_usage_periods',
        'subscription_history',
        'payment',
        'payment_orders',
        'api_key',
        'project'
    ]
    LOOP
        IF NOT EXISTS (
            SELECT 1
            FROM pg_constraint c
            WHERE c.contype = 'f'
              AND c.conrelid = format('public.%I', target_table)::regclass
              AND c.confrelid = 'public.account'::regclass
              AND array_length(c.conkey, 1) = 1
              AND array_length(c.confkey, 1) = 1
              AND c.conkey[1] = (
                  SELECT attnum
                  FROM pg_attribute
                  WHERE attrelid = c.conrelid
                    AND attname = 'account_id'
                    AND NOT attisdropped
              )
              AND c.confkey[1] = (
                  SELECT attnum
                  FROM pg_attribute
                  WHERE attrelid = 'public.account'::regclass
                    AND attname = 'account_id'
                    AND NOT attisdropped
              )
        ) THEN
            EXECUTE format(
                'ALTER TABLE public.%I
                 ADD CONSTRAINT %I
                 FOREIGN KEY (account_id)
                 REFERENCES public.account(account_id)
                 ON DELETE RESTRICT',
                target_table,
                target_table || '_account_id_fk'
            );
        END IF;
    END LOOP;
END $$;

COMMIT;