
-- Grain: one row per provider.
-- Preserve staffing and service-line attributes from the reference data.

SELECT
    provider_id,
    provider_name,
    clinic,
    region,
    service_line,
    baseline_fte,
    nominal_slots_per_hour,
    typical_net_revenue_per_visit
FROM {{ source('raw', 'reference_provider') }}
  