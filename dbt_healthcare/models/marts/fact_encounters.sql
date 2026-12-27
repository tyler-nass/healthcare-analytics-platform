
-- Grain: one row per completed clinical encounter.
-- Associate encounters with their patient, provider and appointment dates.
-- Retain financial amounts separately from appointment-level measures.

WITH encounters AS (

    SELECT *
    FROM {{ ref('stg_encounters') }}

),

appointments AS (

    SELECT *
    FROM {{ ref('fact_appointments') }}

)

SELECT
    e.encounter_id,
    e.appointment_id,
    a.patient_id,
    a.provider_id,
    a.week_start,
    a.appointment_date,

    1 AS encounter_count,

    e.direct_patient_minutes,

    -- Retain integer minutes for reconciliation while exposing hours
    -- for clinical utilization and productivity calculations.
    e.direct_patient_minutes / 60.0 AS direct_patient_hours,

    e.gross_charge,
    e.estimated_net_revenue

FROM encounters AS e

LEFT JOIN appointments AS a
    ON e.appointment_id = a.appointment_id
