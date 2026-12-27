-- Grain: one row per provider per reporting week.
-- Budget amounts use baseline rather than realized activity.

SELECT
    provider_id,
    week_start,
    estimated_revenue_budget

FROM {{ source('raw', 'budgets') }}