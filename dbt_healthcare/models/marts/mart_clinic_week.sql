
-- Grain: one row per clinic per reporting week.
--
-- Recalculate ratios from aggregated numerators and denominators
-- rather than averaging provider-level percentages.

WITH clinic_activity AS (

    SELECT
        clinic,
        region,
        week_start,

        COUNT(DISTINCT provider_id) AS provider_count,

        SUM(clinical_fte) AS clinical_fte,
        SUM(scheduled_clinical_hours) AS scheduled_clinical_hours,
        SUM(direct_patient_minutes) AS direct_patient_minutes,
        SUM(available_slots) AS available_slots,

        SUM(total_appointments) AS total_appointments,
        SUM(scheduled_appointments) AS scheduled_appointments,
        SUM(same_day_addons) AS same_day_addons,
        SUM(completed_visits) AS completed_visits,
        SUM(no_shows) AS no_shows,
        SUM(late_cancellations) AS late_cancellations,
        SUM(encounters) AS encounters,

        SUM(gross_charges) AS gross_charges,
        SUM(estimated_net_revenue) AS estimated_net_revenue,

        -- Access measurements represent unweighted averages
        -- across the provider-week records within each clinic.
        AVG(third_next_available_days)
            AS avg_third_next_available_days,

        AVG(new_patient_wait_days)
            AS avg_new_patient_wait_days

    FROM {{ ref('mart_provider_week') }}

    GROUP BY
        clinic,
        region,
        week_start

)

SELECT
    *,

    direct_patient_minutes / 60.0 AS direct_patient_hours,

    scheduled_appointments * 1.0
        / NULLIF(available_slots, 0) AS slot_utilization,

    completed_visits * 1.0
        / NULLIF(total_appointments, 0) AS kept_rate,

    no_shows * 1.0
        / NULLIF(scheduled_appointments, 0) AS no_show_rate,

    (direct_patient_minutes / 60.0)
        / NULLIF(scheduled_clinical_hours, 0) AS clinical_utilization,

    completed_visits * 1.0
        / NULLIF(scheduled_clinical_hours, 0) AS visits_per_clinical_hour,

    estimated_net_revenue
        / NULLIF(encounters, 0) AS revenue_per_encounter

FROM clinic_activity
