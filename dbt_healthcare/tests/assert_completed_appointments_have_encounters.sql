
-- Every completed appointment must produce exactly one encounter.
-- No encounter should exist for a no-show or cancelled appointment.
-- A dbt singular data test passes when its query returns zero rows.

WITH completed_appointments AS (

    SELECT appointment_id
    FROM {{ ref('fact_appointments') }}
    WHERE appointment_status = 'completed'

),

encounters AS (

    SELECT appointment_id
    FROM {{ ref('fact_encounters') }}

)

SELECT
    COALESCE(a.appointment_id, e.appointment_id) AS appointment_id

FROM completed_appointments AS a

FULL OUTER JOIN encounters AS e
    ON a.appointment_id = e.appointment_id

WHERE
    a.appointment_id IS NULL
    OR e.appointment_id IS NULL
