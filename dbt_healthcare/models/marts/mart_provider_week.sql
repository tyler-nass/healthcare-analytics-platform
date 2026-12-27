
-- Grain: one row per provider per reporting week.
--
-- Aggregate appointment and encounter facts independently before
-- joining to capacity benchmarks. This prevents duplicated measures
-- caused by joining transactional tables at different grains.

WITH appointment_week AS (

    SELECT
        provider_id,
        week_start,

        SUM(appointment_count) AS total_appointments,
        SUM(scheduled_appointment_count) AS scheduled_appointments,
        SUM(same_day_addon_count) AS same_day_addons,
        SUM(completed_visit_count) AS completed_visits,
        SUM(no_show_count) AS no_shows,
        SUM(late_cancellation_count) AS late_cancellations,

        COUNT(DISTINCT CASE
            WHEN appointment_status = 'completed' THEN patient_id
        END) AS unique_patients

    FROM {{ ref('fact_appointments') }}

    GROUP BY
        provider_id,
        week_start

),

encounter_week AS (

    SELECT
        provider_id,
        week_start,
        SUM(encounter_count) AS encounters,
        SUM(direct_patient_minutes) AS direct_patient_minutes,
        SUM(gross_charge) AS gross_charges,
        SUM(estimated_net_revenue) AS estimated_net_revenue

    FROM {{ ref('fact_encounters') }}

    GROUP BY
        provider_id,
        week_start

),

combined AS (

    SELECT
        r.provider_id,
        r.provider_name,
        r.week_start,
        r.clinic,
        r.region,
        r.service_line,

        -- Capacity and access metrics originate from weekly benchmarks.
        r.clinical_fte,
        r.scheduled_clinical_hours,
        r.available_slots,
        r.documentation_hours,
        r.avg_documentation_lag_hours,
        r.third_next_available_days,
        r.new_patient_wait_days,

        -- Activity metrics originate from transactional facts.
        COALESCE(a.total_appointments, 0) AS total_appointments,
        COALESCE(a.scheduled_appointments, 0) AS scheduled_appointments,
        COALESCE(a.same_day_addons, 0) AS same_day_addons,
        COALESCE(a.completed_visits, 0) AS completed_visits,
        COALESCE(a.no_shows, 0) AS no_shows,
        COALESCE(a.late_cancellations, 0) AS late_cancellations,
        COALESCE(a.unique_patients, 0) AS unique_patients,

        COALESCE(e.encounters, 0) AS encounters,
        COALESCE(e.direct_patient_minutes, 0) AS direct_patient_minutes,
        COALESCE(e.direct_patient_minutes, 0) / 60.0 AS direct_patient_hours,

        COALESCE(e.gross_charges, 0) AS gross_charges,
        COALESCE(e.estimated_net_revenue, 0) AS estimated_net_revenue

    FROM {{ ref('stg_provider_week') }} AS r

    LEFT JOIN appointment_week AS a
        ON r.provider_id = a.provider_id
        AND r.week_start = a.week_start

    LEFT JOIN encounter_week AS e
        ON r.provider_id = e.provider_id
        AND r.week_start = e.week_start

),

calculated_metrics AS (

    SELECT
        *,

        -- Return NULL rather than zero when a denominator is unavailable.
        scheduled_appointments * 1.0
            / NULLIF(available_slots, 0) AS slot_utilization,

        completed_visits * 1.0
            / NULLIF(total_appointments, 0) AS kept_rate,

        no_shows * 1.0
            / NULLIF(scheduled_appointments, 0) AS no_show_rate,

        direct_patient_hours
            / NULLIF(scheduled_clinical_hours, 0) AS clinical_utilization,

        completed_visits * 1.0
            / NULLIF(scheduled_clinical_hours, 0) AS visits_per_clinical_hour,

        estimated_net_revenue
            / NULLIF(encounters, 0) AS revenue_per_encounter

    FROM combined

)

SELECT
    m.*,

    -- Service-line targets are maintained separately from observed metrics.
    t.slot_utilization_target,
    t.kept_rate_target,
    t.no_show_rate_max,
    t.third_next_available_max_days,
    t.documentation_lag_max_hours,
    t.completed_visits_per_scheduled_hour_target,

    m.slot_utilization - t.slot_utilization_target
        AS slot_utilization_target_variance,

    m.kept_rate - t.kept_rate_target
        AS kept_rate_target_variance

FROM calculated_metrics AS m

LEFT JOIN {{ ref('stg_performance_targets') }} AS t
    ON m.service_line = t.service_line
