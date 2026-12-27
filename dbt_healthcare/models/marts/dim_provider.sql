
-- Grain: one row per provider.
-- Supports operational analysis across providers and service lines.

SELECT
    provider_id,
    provider_name,
    clinic,
    region,
    service_line,
    baseline_fte,
    nominal_slots_per_hour,
    typical_net_revenue_per_visit
FROM {{ ref('stg_providers') }}
  