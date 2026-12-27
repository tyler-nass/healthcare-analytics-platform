
-- Grain: one row per appointment.
-- Add standardized, additive measures for operational reporting.

WITH appointments AS (

    SELECT *
    FROM {{ ref('stg_appointments') }}

)

SELECT
    appointment_id,
    patient_id,
    provider_id,
    week_start,
    appointment_date,
    appointment_status,
    is_same_day_addon,

    1 AS appointment_count,

    -- Exclude same-day add-ons from standard scheduled demand.
    CASE
        WHEN NOT is_same_day_addon THEN 1
        ELSE 0
    END AS scheduled_appointment_count,

    CASE
        WHEN is_same_day_addon THEN 1
        ELSE 0
    END AS same_day_addon_count,

    CASE
        WHEN appointment_status = 'completed' THEN 1
        ELSE 0
    END AS completed_visit_count,

    CASE
        WHEN appointment_status = 'no_show' THEN 1
        ELSE 0
    END AS no_show_count,

    CASE
        WHEN appointment_status = 'late_cancel' THEN 1
        ELSE 0
    END AS late_cancellation_count

FROM appointments
