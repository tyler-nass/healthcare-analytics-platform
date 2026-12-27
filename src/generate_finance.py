
"""
Generate synthetic payroll, claims, payments and revenue budgets.

The financial datasets extend the existing clinical transactions while
preserving source encounter charges and estimated net revenue.

All compensation, payer assignments and payment behavior are fictional.
"""

from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "dbt_healthcare" / "dev.duckdb"


def generate_financial_data() -> None:
    """Generate repeatable financial source tables in DuckDB."""

    with duckdb.connect(str(DATABASE_PATH)) as connection:

        connection.execute("BEGIN TRANSACTION")

        try:

            # Payroll: assume a 40-hour full-time workweek.
            # Paid hours must cover scheduled clinical hours.
            connection.execute("""
                CREATE OR REPLACE TABLE raw.payroll AS

                WITH hours AS (
                    SELECT
                        provider_id,
                        week_start,

                        CAST(
                            ROUND(
                                GREATEST(
                                    clinical_fte * 40,
                                    scheduled_clinical_hours
                                ),
                                2
                            ) AS DECIMAL(10, 2)
                        ) AS paid_hours,

                        -- Deterministic fictional compensation rates.
                        85 + (
                            CAST(SUBSTR(provider_id, 2) AS INTEGER) % 6
                        ) * 5 AS hourly_rate

                    FROM raw.reference_provider_week
                )

                SELECT
                    provider_id,
                    week_start,
                    paid_hours,
                    hourly_rate,

                    CAST(
                        ROUND(paid_hours * hourly_rate, 2)
                        AS DECIMAL(14, 2)
                    ) AS payroll_cost

                FROM hours
            """)

            # One simplified professional claim per completed encounter.
            # Payer assignment remains consistent for each synthetic patient.
            connection.execute("""
                CREATE OR REPLACE TABLE raw.claims AS

                WITH claim_source AS (
                    SELECT
                        e.encounter_id,
                        a.patient_id,
                        a.provider_id,
                        a.week_start,
                        a.appointment_date AS service_date,

                        e.gross_charge,
                        e.estimated_net_revenue AS expected_reimbursement,

                        CAST(
                            SUBSTR(e.encounter_id, 3) AS INTEGER
                        ) AS claim_sequence,

                        CAST(
                            SUBSTR(a.patient_id, 3) AS INTEGER
                        ) % 10 AS payer_group

                    FROM raw.encounters AS e

                    INNER JOIN raw.appointments AS a
                        ON e.appointment_id = a.appointment_id
                )

                SELECT
                    'CL' || SUBSTR(encounter_id, 3) AS claim_id,
                    encounter_id,
                    patient_id,
                    provider_id,
                    week_start,
                    service_date,
                    service_date + 2 AS claim_date,
                    claim_sequence,

                    CASE
                        WHEN payer_group < 4 THEN 'Medicaid'
                        WHEN payer_group < 6 THEN 'Medicare'
                        WHEN payer_group < 9 THEN 'Commercial'
                        ELSE 'Self-pay'
                    END AS payer,

                    gross_charge,
                    expected_reimbursement,

                    CASE
                        WHEN claim_sequence % 10 = 0 THEN 'open'
                        WHEN claim_sequence % 10 = 1 THEN 'partial'
                        ELSE 'paid'
                    END AS claim_status

                FROM claim_source
            """)

            # Fully paid claims receive expected reimbursement.
            # Partial claims receive 60%; open claims receive no payment.
            connection.execute("""
                CREATE OR REPLACE TABLE raw.payments AS

                SELECT
                    'PM' || SUBSTR(claim_id, 3) AS payment_id,
                    claim_id,

                    service_date + CAST(
                        14 + claim_sequence % 31 AS INTEGER
                    ) AS payment_date,

                    CAST(
                        CASE
                            WHEN claim_status = 'partial'
                                THEN ROUND(expected_reimbursement * 0.60, 2)
                            ELSE expected_reimbursement
                        END AS DECIMAL(14, 2)
                    ) AS payment_amount

                FROM raw.claims

                WHERE claim_status IN ('paid', 'partial')
            """)

            # Establish a budget using baseline staffing, expected
            # capacity, service-line targets and reimbursement assumptions.
            # Unlike actual revenue, this is not driven by realized visits.
            connection.execute("""
                CREATE OR REPLACE TABLE raw.budgets AS

                SELECT
                    w.provider_id,
                    w.week_start,

                    CAST(
                        ROUND(
                            p.baseline_fte
                            * 32
                            * p.nominal_slots_per_hour
                            * t.slot_utilization_target
                            * t.kept_rate_target
                            * p.typical_net_revenue_per_visit,
                            2
                        ) AS DECIMAL(14, 2)
                    ) AS estimated_revenue_budget

                FROM raw.reference_provider_week AS w

                INNER JOIN raw.reference_provider AS p
                    ON w.provider_id = p.provider_id

                INNER JOIN raw.reference_targets AS t
                    ON w.service_line = t.service_line
            """)

            connection.execute("COMMIT")

        except Exception:
            connection.execute("ROLLBACK")
            raise

        # Report volumes only after all tables have been committed.
        for table_name in ("payroll", "claims", "payments", "budgets"):

            row_count = connection.execute(
                f"SELECT COUNT(*) FROM raw.{table_name}"
            ).fetchone()[0]

            print(f"raw.{table_name}: {row_count:,} records")

    print("\nSynthetic financial data generation completed successfully.")


if __name__ == "__main__":
    generate_financial_data()
