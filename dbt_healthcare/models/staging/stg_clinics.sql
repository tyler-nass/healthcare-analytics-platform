
-- Grain: one row per clinic.
-- Preserve the operational context associated with each location.

SELECT
    clinic,
    region,
    operating_context
FROM {{ source('raw', 'reference_clinic') }}
  