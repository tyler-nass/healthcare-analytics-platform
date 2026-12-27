
-- Grain: one row per appointment.
-- Standardize appointment status before downstream aggregation.

SELECT
    appointment_id,
    patient_id,
    provider_id,
    week_start,
    appointment_date,
    LOWER(TRIM(appointment_status)) AS appointment_status,
    is_same_day_addon
FROM {{ source('raw', 'appointments') }}
  