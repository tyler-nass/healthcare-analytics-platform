-- Paid hours must cover scheduled clinical service availability.
-- Direct patient care cannot exceed scheduled clinical hours.

SELECT
    provider_id,
    week_start,
    paid_hours,
    scheduled_clinical_hours,
    direct_patient_hours

FROM {{ ref('mart_workforce_week') }}

WHERE
    paid_hours < scheduled_clinical_hours
    OR direct_patient_hours > scheduled_clinical_hours + 0.000001
    OR paid_hours < 0
    OR direct_patient_hours < 0