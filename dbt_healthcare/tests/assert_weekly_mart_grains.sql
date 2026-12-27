
-- Verify that reporting marts contain no duplicate business keys.

SELECT
    'provider_week' AS model_name,
    provider_id AS entity_id,
    week_start,
    COUNT(*) AS record_count

FROM {{ ref('mart_provider_week') }}

GROUP BY provider_id, week_start
HAVING COUNT(*) > 1

UNION ALL

SELECT
    'clinic_week' AS model_name,
    clinic AS entity_id,
    week_start,
    COUNT(*) AS record_count

FROM {{ ref('mart_clinic_week') }}

GROUP BY clinic, week_start
HAVING COUNT(*) > 1
