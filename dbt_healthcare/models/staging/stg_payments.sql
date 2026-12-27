-- Grain: one row per simulated payment transaction.

SELECT
    payment_id,
    claim_id,
    payment_date,
    payment_amount

FROM {{ source('raw', 'payments') }}