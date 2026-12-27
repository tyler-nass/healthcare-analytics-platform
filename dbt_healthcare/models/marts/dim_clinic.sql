
-- Grain: one row per clinic.
-- Published organizational hierarchy and operational context.

SELECT
    clinic,
    region,
    operating_context
FROM {{ ref('stg_clinics') }}
  