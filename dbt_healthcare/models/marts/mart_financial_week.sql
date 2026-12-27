
-- Grain: one row per provider per service week.
--
-- Compare estimated encounter revenue against budget, reimbursement,
-- and provider payroll costs.
--
-- Collections are attributed to the original service week, not the
-- payment date. This is a service-cohort financial analysis.

WITH claims AS (

    SELECT
        provider_id,
        week_start,

        COUNT(*) AS claim_count,
        SUM(gross_charge) AS gross_charges,
        SUM(expected_reimbursement) AS expected_reimbursement,
        SUM(amount_collected) AS amount_collected,

        SUM(outstanding_expected_reimbursement)
            AS outstanding_expected_reimbursement

    FROM {{ ref('fact_claims') }}

    GROUP BY
        provider_id,
        week_start

)

SELECT
    m.provider_id,
    m.provider_name,
    m.week_start,
    m.clinic,
    m.region,
    m.service_line,

    m.completed_visits,

    COALESCE(c.claim_count, 0) AS claim_count,
    COALESCE(c.gross_charges, 0) AS gross_charges,

    m.estimated_net_revenue,

    COALESCE(c.expected_reimbursement, 0)
        AS expected_reimbursement,

    COALESCE(c.amount_collected, 0) AS amount_collected,

    COALESCE(c.outstanding_expected_reimbursement, 0)
        AS outstanding_expected_reimbursement,

    b.estimated_revenue_budget,

    m.estimated_net_revenue - b.estimated_revenue_budget
        AS estimated_revenue_variance,

    w.payroll_cost,

    -- Illustrative revenue remaining after provider labor.
    -- This excludes overhead, benefits, supplies and other expenses.
    m.estimated_net_revenue - w.payroll_cost
        AS estimated_revenue_less_provider_payroll,

    COALESCE(c.amount_collected, 0)
        / NULLIF(c.expected_reimbursement, 0)
        AS expected_reimbursement_collection_rate,

    m.estimated_net_revenue
        / NULLIF(m.completed_visits, 0) AS revenue_per_visit

FROM {{ ref('mart_provider_week') }} AS m

LEFT JOIN claims AS c
    ON m.provider_id = c.provider_id
    AND m.week_start = c.week_start

LEFT JOIN {{ ref('stg_budgets') }} AS b
    ON m.provider_id = b.provider_id
    AND m.week_start = b.week_start

LEFT JOIN {{ ref('mart_workforce_week') }} AS w
    ON m.provider_id = w.provider_id
    AND m.week_start = w.week_start
