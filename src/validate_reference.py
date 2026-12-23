
"""
Profile and validate the healthcare reference tables.

These checks establish operational reconciliation benchmarks before
generating synthetic appointment-level and encounter-level records.
"""

from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "dbt_healthcare" / "dev.duckdb"


def validate_reference_data() -> None:
    """Report source volumes, operational totals and data quality exceptions."""

    # Open the warehouse in read-only mode because validation must not
    # modify the underlying source data.
    with duckdb.connect(str(DATABASE_PATH), read_only=True) as connection:

        summary_query = """
            SELECT
                COUNT(*) AS provider_week_records,
                COUNT(DISTINCT provider_id) AS providers,
                COUNT(DISTINCT clinic) AS clinics,
                COUNT(DISTINCT week_start) AS weeks,
                SUM(available_slots) AS available_slots,
                SUM(scheduled_appointments) AS scheduled_appointments,
                SUM(same_day_addons) AS same_day_addons,
                SUM(completed_visits) AS completed_visits,
                SUM(no_shows) AS no_shows,
                SUM(late_cancellations) AS late_cancellations,
                SUM(gross_charges) AS gross_charges,
                SUM(estimated_net_revenue) AS estimated_net_revenue
            FROM raw.reference_provider_week
        """

        result = connection.execute(summary_query)
        columns = [column[0] for column in result.description]
        values = result.fetchone()

        print("\nHEALTHCARE REFERENCE DATA SUMMARY")
        print("=" * 50)

        for column, value in zip(columns, values):
            print(f"{column:<30} {value}")

        # Evaluate the assumed provider-week grain and appointment
        # outcome reconciliation before generating detailed records.
        quality_query = """
            SELECT
                (
                    SELECT COUNT(*)
                    FROM (
                        SELECT provider_id, week_start
                        FROM raw.reference_provider_week
                        GROUP BY provider_id, week_start
                        HAVING COUNT(*) > 1
                    ) duplicate_keys
                ) AS duplicate_provider_weeks,

                COUNT(*) FILTER (
                    WHERE scheduled_appointments
                        + same_day_addons
                        <> completed_visits
                        + no_shows
                        + late_cancellations
                ) AS appointment_balance_exceptions,

                COUNT(*) FILTER (
                    WHERE unique_patients > completed_visits
                ) AS unique_patient_exceptions,

                COUNT(*) FILTER (
                    WHERE scheduled_appointments > available_slots
                ) AS capacity_exceptions,

                COUNT(*) FILTER (
                    WHERE direct_patient_hours > scheduled_clinical_hours
                ) AS direct_hour_exceptions

            FROM raw.reference_provider_week
        """

        result = connection.execute(quality_query)
        columns = [column[0] for column in result.description]
        values = result.fetchone()

        print("\nREFERENCE DATA QUALITY PROFILE")
        print("=" * 50)

        for column, value in zip(columns, values):
            print(f"{column:<34} {value}")


if __name__ == "__main__":
    validate_reference_data()
