
-- Grain: one row per service line.
-- Centralize operational targets for consistent downstream reporting.

SELECT
    service_line,
    slot_utilization_target,
    kept_rate_target,
    no_show_rate_max,
    third_next_available_max_days,
    documentation_lag_max_hours,
    completed_visits_per_scheduled_hour_target

FROM {{ source('raw', 'reference_targets') }}
