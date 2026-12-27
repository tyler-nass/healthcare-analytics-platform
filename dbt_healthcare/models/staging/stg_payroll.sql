-- Grain: one row per provider per reporting week.

SELECT
    provider_id,
    week_start,
    paid_hours,
    hourly_rate,
    payroll_cost

FROM {{ source('raw', 'payroll') }}