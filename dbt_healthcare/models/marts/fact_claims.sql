
-- Grain: one row per healthcare claim.
--
-- Aggregate payments before joining them to claims. This supports
-- multiple payments per claim without duplicating financial balances.

WITH payments AS (

    SELECT
        claim_id,
        COUNT(*) AS payment_count,
        SUM(payment_amount) AS amount_collected,
        MAX(payment_date) AS last_payment_date

    FROM {{ ref('stg_payments') }}

    GROUP BY claim_id

)

SELECT
    c.claim_id,
    c.encounter_id,
    c.patient_id,
    c.provider_id,
    c.week_start,
    c.service_date,
    c.claim_date,
    c.payer,
    c.claim_status,

    c.gross_charge,
    c.expected_reimbursement,

    COALESCE(p.payment_count, 0) AS payment_count,
    COALESCE(p.amount_collected, 0) AS amount_collected,
    p.last_payment_date,

    c.expected_reimbursement
        - COALESCE(p.amount_collected, 0)
        AS outstanding_expected_reimbursement

FROM {{ ref('stg_claims') }} AS c

LEFT JOIN payments AS p
    ON c.claim_id = p.claim_id
