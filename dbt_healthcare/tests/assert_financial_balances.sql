-- Ensure financial balances reconcile at the claim level.

SELECT
    claim_id,
    expected_reimbursement,
    amount_collected,
    outstanding_expected_reimbursement

FROM {{ ref('fact_claims') }}

WHERE
    amount_collected + outstanding_expected_reimbursement
        IS DISTINCT FROM expected_reimbursement
    OR amount_collected < 0
    OR outstanding_expected_reimbursement < 0
    OR (claim_status = 'open' AND payment_count <> 0)
    OR (
        claim_status = 'paid'
        AND amount_collected <> expected_reimbursement
    )