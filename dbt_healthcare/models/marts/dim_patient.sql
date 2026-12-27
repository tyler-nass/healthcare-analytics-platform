
-- Grain: one row per fictional patient.
-- Published patient dimension for analytical relationships.

SELECT
    patient_id,
    assigned_provider_id
FROM {{ ref('stg_patients') }}
  