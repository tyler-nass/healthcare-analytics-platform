
-- Grain: one row per provider per reporting week.
--
-- Integrate clinical service delivery with simulated payroll data
-- to calculate provider productivity and labor efficiency.

SELECT
    m.provider_id,
    m.provider_name,
    m.week_start,
    m.clinic,
    m.region,
    m.service_line,

    m.clinical_fte,
    m.scheduled_clinical_hours,
    m.direct_patient_hours,
    m.documentation_hours,
    m.completed_visits,

    p.paid_hours,
    p.hourly_rate,
    p.payroll_cost,

    -- Use paid hours rather than scheduled clinical hours.
    m.direct_patient_hours
        / NULLIF(p.paid_hours, 0) AS productivity_rate,

    -- Illustrative organizational productivity target.
    0.55 AS productivity_target,

    m.direct_patient_hours
        / NULLIF(p.paid_hours, 0) - 0.55
        AS productivity_target_variance,

    CASE
        WHEN p.paid_hours IS NULL OR p.paid_hours = 0 THEN NULL
        WHEN m.direct_patient_hours / p.paid_hours >= 0.55 THEN TRUE
        ELSE FALSE
    END AS meets_productivity_target,

    p.payroll_cost
        / NULLIF(m.completed_visits, 0) AS labor_cost_per_visit,

    p.payroll_cost
        / NULLIF(m.direct_patient_hours, 0) AS labor_cost_per_service_hour

FROM {{ ref('mart_provider_week') }} AS m

LEFT JOIN {{ ref('stg_payroll') }} AS p
    ON m.provider_id = p.provider_id
    AND m.week_start = p.week_start
