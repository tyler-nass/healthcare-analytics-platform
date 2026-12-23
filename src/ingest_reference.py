
"""
Load synthetic healthcare reference data into the DuckDB warehouse.

The reference tables preserve the original weekly operational dataset
and provide reconciliation benchmarks for downstream healthcare models.

This pipeline is repeatable: rerunning it replaces the reference tables
rather than appending duplicate records.
"""

from pathlib import Path

import duckdb
from openpyxl import load_workbook


# Repository-relative paths support local development and future CI builds.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

SOURCE_FILE = (
    PROJECT_ROOT
    / "data"
    / "reference"
    / "Facktor_Synthetic_Health_Center_Operations.xlsx"
)

DATABASE_PATH = PROJECT_ROOT / "dbt_healthcare" / "dev.duckdb"


# Explicit source schemas provide a predictable data contract.
# Monetary values use DECIMAL to avoid floating-point rounding issues.
TABLE_SCHEMAS = {
    "Fact_Provider_Week": (
        "reference_provider_week",
        """
        week_start DATE
        week_number INTEGER
        year INTEGER
        month_number INTEGER
        quarter VARCHAR
        provider_id VARCHAR
        provider_name VARCHAR
        clinic VARCHAR
        region VARCHAR
        service_line VARCHAR
        clinical_fte DOUBLE
        scheduled_clinical_hours DOUBLE
        available_slots INTEGER
        scheduled_appointments INTEGER
        completed_visits INTEGER
        no_shows INTEGER
        late_cancellations INTEGER
        same_day_addons INTEGER
        unique_patients INTEGER
        direct_patient_hours DOUBLE
        documentation_hours DOUBLE
        avg_documentation_lag_hours DOUBLE
        third_next_available_days DOUBLE
        new_patient_wait_days DOUBLE
        gross_charges DECIMAL(14, 2)
        estimated_net_revenue DECIMAL(14, 2)
        """,
    ),
    "Dim_Provider": (
        "reference_provider",
        """
        provider_id VARCHAR
        provider_name VARCHAR
        clinic VARCHAR
        region VARCHAR
        service_line VARCHAR
        baseline_fte DOUBLE
        nominal_slots_per_hour DOUBLE
        typical_net_revenue_per_visit DECIMAL(14, 2)
        """,
    ),
    "Dim_Clinic": (
        "reference_clinic",
        """
        clinic VARCHAR
        region VARCHAR
        operating_context VARCHAR
        """,
    ),
    "Targets": (
        "reference_targets",
        """
        service_line VARCHAR
        slot_utilization_target DOUBLE
        kept_rate_target DOUBLE
        no_show_rate_max DOUBLE
        third_next_available_max_days DOUBLE
        documentation_lag_max_hours DOUBLE
        completed_visits_per_scheduled_hour_target DOUBLE
        """,
    ),
}


def load_worksheet(
    connection: duckdb.DuckDBPyConnection,
    worksheet,
    table_name: str,
    schema_definition: str,
) -> int:
    """Validate a worksheet and load its records into a raw table."""

    column_definitions = [
        line.strip()
        for line in schema_definition.splitlines()
        if line.strip()
    ]

    expected_columns = [
        definition.split()[0]
        for definition in column_definitions
    ]

    rows = worksheet.iter_rows(values_only=True)

    # Normalize Excel column headers to lowercase SQL identifiers.
    actual_columns = [
        str(value).strip().lower()
        for value in next(rows, ())
    ]

    # Stop ingestion if the source structure unexpectedly changes.
    if actual_columns != expected_columns:
        raise ValueError(
            f"Schema mismatch in {worksheet.title}.\n"
            f"Expected: {expected_columns}\n"
            f"Actual: {actual_columns}"
        )

    records = []

    for row in rows:
        # Ignore completely empty worksheet rows.
        if not any(value is not None for value in row):
            continue

        if len(row) > len(expected_columns):
            raise ValueError(
                f"Unexpected extra columns in {worksheet.title}."
            )

        # Preserve missing trailing values as SQL NULLs.
        records.append(
            tuple(row) + (None,) * (len(expected_columns) - len(row))
        )

    if not records:
        raise ValueError(f"No records found in {worksheet.title}.")

    # Identifiers and types originate from the fixed schemas above.
    column_sql = ", ".join(column_definitions)

    connection.execute(
        f"CREATE OR REPLACE TABLE raw.{table_name} ({column_sql})"
    )

    # Parameterized inserts keep source values separate from SQL syntax.
    placeholders = ", ".join("?" for _ in expected_columns)

    connection.executemany(
        f"INSERT INTO raw.{table_name} VALUES ({placeholders})",
        records,
    )

    return len(records)


def ingest_reference_data() -> None:
    """Load all reference tables as a single database transaction."""

    if not SOURCE_FILE.is_file():
        raise FileNotFoundError(f"Source file not found: {SOURCE_FILE}")

    workbook = load_workbook(
        SOURCE_FILE,
        read_only=True,
        data_only=True,
    )

    try:
        with duckdb.connect(str(DATABASE_PATH)) as connection:

            connection.execute("BEGIN TRANSACTION")

            try:
                connection.execute("CREATE SCHEMA IF NOT EXISTS raw")

                results = {}

                for sheet_name, (table_name, schema) in TABLE_SCHEMAS.items():

                    results[table_name] = load_worksheet(
                        connection,
                        workbook[sheet_name],
                        table_name,
                        schema,
                    )

                # Commit only after every source table loads successfully.
                connection.execute("COMMIT")

            except Exception:
                # Avoid leaving the warehouse partially refreshed.
                connection.execute("ROLLBACK")
                raise

            print("\nReference ingestion completed successfully.")
            print(f"Database: {DATABASE_PATH}\n")

            for table_name, record_count in results.items():
                print(f"raw.{table_name}: {record_count:,} records")

    finally:
        workbook.close()


if __name__ == "__main__":
    ingest_reference_data()
