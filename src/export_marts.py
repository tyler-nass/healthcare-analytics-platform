
"""
Export validated healthcare analytics datasets for reporting.

The provider-week export integrates operational, workforce and
financial metrics at a consistent grain.

The payer export supports reimbursement analysis without exposing
individual synthetic patient records.
"""

from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "dbt_healthcare" / "dev.duckdb"
OUTPUT_PATH = PROJECT_ROOT / "data" / "processed"


REPORT_QUERIES = {
    "report_provider_week": """
        SELECT
            p.*,

            w.paid_hours,
            w.payroll_cost,
            w.productivity_rate,
            w.productivity_target,
            w.productivity_target_variance,
            w.meets_productivity_target,
            w.labor_cost_per_visit,
            w.labor_cost_per_service_hour,

            f.claim_count,
            f.expected_reimbursement,
            f.amount_collected,
            f.outstanding_expected_reimbursement,
            f.estimated_revenue_budget,
            f.estimated_revenue_variance,
            f.estimated_revenue_less_provider_payroll,
            f.expected_reimbursement_collection_rate

        FROM main.mart_provider_week AS p

        LEFT JOIN main.mart_workforce_week AS w
            ON p.provider_id = w.provider_id
            AND p.week_start = w.week_start

        LEFT JOIN main.mart_financial_week AS f
            ON p.provider_id = f.provider_id
            AND p.week_start = f.week_start

        ORDER BY p.provider_id, p.week_start
    """,

    "report_payer_week": """
        SELECT
            provider_id,
            week_start,
            payer,

            COUNT(*) AS claim_count,
            SUM(gross_charge) AS gross_charges,
            SUM(expected_reimbursement) AS expected_reimbursement,
            SUM(amount_collected) AS amount_collected,

            SUM(outstanding_expected_reimbursement)
                AS outstanding_expected_reimbursement

        FROM main.fact_claims

        GROUP BY
            provider_id,
            week_start,
            payer

        ORDER BY
            provider_id,
            week_start,
            payer
    """,

    "report_clinic_week": """
        SELECT *
        FROM main.mart_clinic_week
        ORDER BY clinic, week_start
    """,
}


def export_marts() -> None:
    """Export business-facing reporting datasets to CSV."""

    OUTPUT_PATH.mkdir(parents=True, exist_ok=True)

    with duckdb.connect(str(DATABASE_PATH), read_only=True) as connection:

        for report_name, query in REPORT_QUERIES.items():

            row_count = connection.execute(
                f"SELECT COUNT(*) FROM ({query}) AS report"
            ).fetchone()[0]

            output_file = OUTPUT_PATH / f"{report_name}.csv"

            # Write to a temporary file before replacing the final export.
            temporary_file = OUTPUT_PATH / f"{report_name}.tmp"

            sql_path = temporary_file.as_posix().replace("'", "''")

            connection.execute(
                f"""
                COPY ({query})
                TO '{sql_path}'
                (FORMAT CSV, HEADER TRUE)
                """
            )

            temporary_file.replace(output_file)

            print(f"Exported {output_file.name}: {row_count:,} records")

    print("\nReporting exports completed successfully.")


if __name__ == "__main__":
    export_marts()
