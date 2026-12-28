"""
Healthcare analytics tool layer.

Provides controlled, read-only access to validated healthcare
metrics for reporting and downstream AI applications.

All calculations operate on synthetic, aggregate healthcare data.
"""

import argparse
import json
from decimal import Decimal
from pathlib import Path

import duckdb


# Resolve the project directory independently of the working directory.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATABASE_PATH = PROJECT_ROOT / "dbt_healthcare" / "dev.duckdb"


# Define the permitted clinic filters.
VALID_CLINICS = (
    "All",
    "Central",
    "Eastside",
    "North Valley",
    "Riverside",
    "Southgate",
)


# Define supported reporting periods using exclusive end dates.
# Periods are assigned using the provider-week start date.
PERIODS = {
    "full_year": ("2026-01-01", "2027-01-01"),
    "h1": ("2026-01-01", "2026-07-01"),
    "h2": ("2026-07-01", "2027-01-01"),
    "q1": ("2026-01-01", "2026-04-01"),
    "q2": ("2026-04-01", "2026-07-01"),
    "q3": ("2026-07-01", "2026-10-01"),
    "q4": ("2026-10-01", "2027-01-01"),
}


def get_metrics(
    clinic: str = "All",
    period: str = "full_year",
    group_by: str = "organization",
) -> dict:
    """
    Retrieve validated operational, workforce, and financial metrics.

    Parameters
    ----------
    clinic:
        A supported clinic name or All.
    period:
        A predefined annual, half-year, or quarterly reporting period.
    group_by:
        Aggregate results by organization or clinic.

    Returns
    -------
    dict
        JSON-compatible healthcare metrics and reporting metadata.
    """

    # Validate inputs before allowing any database interaction.
    if clinic not in VALID_CLINICS:
        raise ValueError(f"Unsupported clinic: {clinic}")

    if period not in PERIODS:
        raise ValueError(f"Unsupported reporting period: {period}")

    if group_by not in ("organization", "clinic"):
        raise ValueError(f"Unsupported grouping: {group_by}")

    if not DATABASE_PATH.is_file():
        raise FileNotFoundError(
            "Database not found. Run the healthcare pipeline first."
        )

    start_date, end_date = PERIODS[period]

    # Choose only from predefined SQL expressions.
    # User-supplied strings are never inserted into the SQL statement.
    grouping = (
        "p.clinic"
        if group_by == "clinic"
        else "'Selected population'"
    )

    # Join the clinical, workforce, and financial marts at their
    # shared provider-week grain to avoid multiplying transactions.
    #
    # Rates are recalculated from aggregated numerators and
    # denominators rather than averaging individual provider rates.
    query = f"""
        SELECT
            {grouping} AS reporting_group,

            COUNT(*) AS provider_weeks,
            COUNT(DISTINCT p.provider_id) AS providers,

            SUM(p.completed_visits) AS completed_visits,
            SUM(p.total_appointments) AS total_appointments,
            SUM(p.available_slots) AS available_slots,
            SUM(p.no_shows) AS no_shows,

            ROUND(
                100.0 * SUM(p.scheduled_appointments)
                / NULLIF(SUM(p.available_slots), 0), 2
            ) AS slot_utilization_pct,

            ROUND(
                100.0 * SUM(p.completed_visits)
                / NULLIF(SUM(p.total_appointments), 0), 2
            ) AS kept_rate_pct,

            ROUND(
                100.0 * SUM(p.no_shows)
                / NULLIF(SUM(p.scheduled_appointments), 0), 2
            ) AS no_show_rate_pct,

            ROUND(
                AVG(p.third_next_available_days), 2
            ) AS avg_third_next_available_days,

            ROUND(
                AVG(p.new_patient_wait_days), 2
            ) AS avg_new_patient_wait_days,

            ROUND(
                SUM(p.scheduled_clinical_hours), 2
            ) AS scheduled_clinical_hours,

            ROUND(
                SUM(p.direct_patient_hours), 2
            ) AS direct_patient_hours,

            ROUND(
                SUM(w.paid_hours), 2
            ) AS paid_hours,

            ROUND(
                100.0 * SUM(p.direct_patient_hours)
                / NULLIF(SUM(w.paid_hours), 0), 2
            ) AS productivity_pct,

            ROUND(
                100.0 * SUM(
                    w.paid_hours * w.productivity_target
                ) / NULLIF(SUM(w.paid_hours), 0), 2
            ) AS productivity_target_pct,

            ROUND(
                GREATEST(
                    0,
                    SUM(w.paid_hours * w.productivity_target)
                    - SUM(p.direct_patient_hours)
                ), 2
            ) AS additional_direct_hours_needed,

            ROUND(SUM(w.payroll_cost), 2) AS payroll_cost,

            ROUND(
                SUM(p.estimated_net_revenue), 2
            ) AS estimated_net_revenue,

            ROUND(
                SUM(f.estimated_revenue_budget), 2
            ) AS revenue_budget,

            ROUND(
                SUM(p.estimated_net_revenue)
                - SUM(f.estimated_revenue_budget), 2
            ) AS revenue_variance,

            ROUND(
                SUM(f.amount_collected), 2
            ) AS amount_collected,

            ROUND(
                SUM(f.outstanding_expected_reimbursement), 2
            ) AS outstanding_reimbursement,

            ROUND(
                100.0 * SUM(f.amount_collected)
                / NULLIF(SUM(f.expected_reimbursement), 0), 2
            ) AS collection_rate_pct

        FROM main.mart_provider_week AS p

        INNER JOIN main.mart_workforce_week AS w
            ON p.provider_id = w.provider_id
            AND p.week_start = w.week_start

        INNER JOIN main.mart_financial_week AS f
            ON p.provider_id = f.provider_id
            AND p.week_start = f.week_start

        WHERE p.week_start >= CAST(? AS DATE)
            AND p.week_start < CAST(? AS DATE)
            AND (? = 'All' OR p.clinic = ?)

        GROUP BY 1
        ORDER BY 1
    """

    # Open the database in read-only mode to prevent modifications.
    # Bind filter values separately from SQL to prevent SQL injection.
    with duckdb.connect(
        str(DATABASE_PATH),
        read_only=True,
    ) as connection:

        result = connection.execute(
            query,
            [start_date, end_date, clinic, clinic],
        )

        columns = [
            column[0] for column in result.description
        ]

        rows = result.fetchall()

    # Convert database records into JSON-compatible dictionaries.
    records = []

    for row in rows:
        record = {
            column: (
                float(value)
                if isinstance(value, Decimal)
                else value
            )
            for column, value in zip(columns, row)
        }

        records.append(record)

    # Return both the metrics and their analytical context.
    return {
        "status": "success" if records else "no_data",
        "data_classification": "Synthetic healthcare data",
        "source_models": [
            "mart_provider_week",
            "mart_workforce_week",
            "mart_financial_week",
        ],
        "grain": "provider-week",
        "clinic": clinic,
        "period": period,
        "start_date": start_date,
        "end_date_exclusive": end_date,
        "group_by": group_by,
        "records": records,
    }


def main():
    """Provide command-line access for development and testing."""

    parser = argparse.ArgumentParser(
        description="Retrieve validated healthcare analytics metrics."
    )

    parser.add_argument(
        "--clinic",
        choices=VALID_CLINICS,
        default="All",
    )

    parser.add_argument(
        "--period",
        choices=tuple(PERIODS),
        default="full_year",
    )

    parser.add_argument(
        "--group-by",
        choices=("organization", "clinic"),
        default="organization",
    )

    args = parser.parse_args()

    # Execute the same function that the AI assistant will use.
    metrics = get_metrics(
        clinic=args.clinic,
        period=args.period,
        group_by=args.group_by,
    )

    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()