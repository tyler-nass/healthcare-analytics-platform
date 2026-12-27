-- Grain: one row per simulated healthcare claim.

SELECT
    claim_id,
    encounter_id,
    patient_id,
    provider_id,
    week_start,
    service_date,
    claim_date,
    payer,
    gross_charge,
    expected_reimbursement,
    claim_status

FROM {{ source('raw', 'claims') }}