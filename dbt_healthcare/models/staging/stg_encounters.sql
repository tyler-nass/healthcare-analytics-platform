
-- Grain: one row per completed clinical encounter.
-- Preserve service duration and estimated financial measures.

SELECT
    encounter_id,
    appointment_id,
    direct_patient_minutes,
    gross_charge,
    estimated_net_revenue
FROM {{ source('raw', 'encounters') }}
  