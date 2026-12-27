
-- Ensure that the published provider-week mart reconciles to the
-- original reference data across operational and financial measures.

SELECT
    COALESCE(r.provider_id, m.provider_id) AS provider_id,
    COALESCE(r.week_start, m.week_start) AS week_start

FROM {{ ref('stg_provider_week') }} AS r

FULL OUTER JOIN {{ ref('mart_provider_week') }} AS m
    ON r.provider_id = m.provider_id
    AND r.week_start = m.week_start

WHERE
    r.provider_id IS NULL
    OR m.provider_id IS NULL
    OR r.scheduled_appointments
        IS DISTINCT FROM m.scheduled_appointments
    OR r.same_day_addons
        IS DISTINCT FROM m.same_day_addons
    OR r.completed_visits
        IS DISTINCT FROM m.completed_visits
    OR r.no_shows
        IS DISTINCT FROM m.no_shows
    OR r.late_cancellations
        IS DISTINCT FROM m.late_cancellations
    OR r.unique_patients
        IS DISTINCT FROM m.unique_patients
    OR r.completed_visits
        IS DISTINCT FROM m.encounters
    OR CAST(ROUND(r.direct_patient_hours * 60) AS BIGINT)
        IS DISTINCT FROM m.direct_patient_minutes
    OR r.gross_charges
        IS DISTINCT FROM m.gross_charges
    OR r.estimated_net_revenue
        IS DISTINCT FROM m.estimated_net_revenue
