
"""
Reconcile generated healthcare transactions against reference benchmarks.

Validation occurs at the provider-week grain so that offsetting errors
across different providers or weeks cannot conceal discrepancies.
"""

from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "dbt_healthcare" / "dev.duckdb"


def reconcile_generated_data() -> None:
    """Compare generated appointment and encounter metrics to source totals."""

    reconciliation_query = """
        WITH generated_provider_week AS (

            SELECT
                a.provider_id,
                a.week_start,

                COUNT(*) FILTER (
                    WHERE NOT a.is_same_day_addon
                ) AS scheduled_appointments,

                COUNT(*) FILTER (
                    WHERE a.is_same_day_addon
                ) AS same_day_addons,

                COUNT(*) FILTER (
                    WHERE a.appointment_status = 'completed'
                ) AS completed_visits,

                COUNT(*) FILTER (
                    WHERE a.appointment_status = 'no_show'
                ) AS no_shows,

                COUNT(*) FILTER (
                    WHERE a.appointment_status = 'late_cancel'
                ) AS late_cancellations,

                COUNT(DISTINCT a.patient_id) FILTER (
                    WHERE a.appointment_status = 'completed'
                ) AS unique_patients,

                COALESCE(
                    SUM(e.direct_patient_minutes), 0
                ) AS direct_patient_minutes,

                COALESCE(SUM(e.gross_charge), 0) AS gross_charges,

                COALESCE(
                    SUM(e.estimated_net_revenue), 0
                ) AS estimated_net_revenue

            FROM raw.appointments AS a

            LEFT JOIN raw.encounters AS e
                ON a.appointment_id = e.appointment_id

            GROUP BY
                a.provider_id,
                a.week_start
        )

        SELECT
            COALESCE(r.provider_id, g.provider_id) AS provider_id,
            COALESCE(r.week_start, g.week_start) AS week_start,

            r.scheduled_appointments AS expected_appointments,
            g.scheduled_appointments AS actual_appointments,

            r.completed_visits AS expected_visits,
            g.completed_visits AS actual_visits,

            r.estimated_net_revenue AS expected_revenue,
            g.estimated_net_revenue AS actual_revenue

        FROM raw.reference_provider_week AS r

        FULL OUTER JOIN generated_provider_week AS g
            ON r.provider_id = g.provider_id
            AND r.week_start = g.week_start

        WHERE
            r.provider_id IS NULL
            OR g.provider_id IS NULL
            OR r.scheduled_appointments
                IS DISTINCT FROM g.scheduled_appointments
            OR r.same_day_addons
                IS DISTINCT FROM g.same_day_addons
            OR r.completed_visits
                IS DISTINCT FROM g.completed_visits
            OR r.no_shows
                IS DISTINCT FROM g.no_shows
            OR r.late_cancellations
                IS DISTINCT FROM g.late_cancellations
            OR r.unique_patients
                IS DISTINCT FROM g.unique_patients
            OR CAST(ROUND(r.direct_patient_hours * 60) AS BIGINT)
                IS DISTINCT FROM g.direct_patient_minutes
            OR r.gross_charges
                IS DISTINCT FROM g.gross_charges
            OR r.estimated_net_revenue
                IS DISTINCT FROM g.estimated_net_revenue
    """

    with duckdb.connect(str(DATABASE_PATH), read_only=True) as connection:

        exceptions = connection.execute(
            reconciliation_query
        ).fetchall()

        print("\nTRANSACTIONAL DATA RECONCILIATION")
        print("=" * 50)
        print(f"Provider-week exceptions: {len(exceptions)}")

        if exceptions:

            for row in exceptions[:10]:
                print(row)

            # A nonzero exit status allows future CI/CD workflows
            # to identify the reconciliation as a failed validation.
            raise SystemExit("FAILED: Source reconciliation exceptions found.")

        print("PASSED: Generated transactions reconcile to source benchmarks.")


if __name__ == "__main__":
    reconcile_generated_data()
