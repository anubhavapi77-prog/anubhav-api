ALTER TABLE public.payment_reconciliation_items
DROP CONSTRAINT IF EXISTS payment_reconciliation_items_result_check;

ALTER TABLE public.payment_reconciliation_items
ADD CONSTRAINT payment_reconciliation_items_result_check
CHECK (result IN (
    'matched',
    'missing_gateway_payment',
    'missing_local_order',
    'status_mismatch',
    'amount_mismatch',
    'currency_mismatch',
    'multiple_captured_payments',
    'error'
));
