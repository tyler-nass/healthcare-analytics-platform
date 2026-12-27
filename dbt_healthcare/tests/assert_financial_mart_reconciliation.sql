-- Preserve the original provider-week grain and financial totals.

WITH financial AS (

    SELECT
        provider_id,
        week_start,
        COUNT(*) AS records,
        SUM(expected_reimbursement) AS expected_reimbursement,
        SUM(claim_count) AS claim_count

    FROM {{ ref('mart_financial_week') }}

    GROUP BY provider_id, week_start

)

SELECT
    COALESCE(m.provider_id, f.provider_id) AS provider_id,
    COALESCE(m.week_start, f.week_start) AS week_start

FROM {{ ref('mart_provider_week') }} AS m

FULL OUTER JOIN financial AS f
    ON m.provider_id = f.provider_id
    AND m.week_start = f.week_start

WHERE
    m.provider_id IS NULL
    OR f.provider_id IS NULL
    OR f.records <> 1
    OR f.claim_count IS DISTINCT FROM m.completed_visits
    OR f.expected_reimbursement
        IS DISTINCT FROM m.estimated_net_revenue