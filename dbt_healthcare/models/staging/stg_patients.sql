
-- Grain: one row per synthetic patient.
-- Standardize the patient population and provider assignment.

SELECT
    patient_id,
    assigned_provider_id
FROM {{ source('raw', 'patients') }}
  