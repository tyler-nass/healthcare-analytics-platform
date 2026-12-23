
"""
Load generated healthcare transactional datasets into DuckDB.

Explicit table schemas enforce predictable data types and primary keys.
All tables are refreshed within a single database transaction.
"""

from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "dbt_healthcare" / "dev.duckdb"
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw"


TABLE_SCHEMAS = {
    "patients": """
        patient_id VARCHAR PRIMARY KEY,
        assigned_provider_id VARCHAR NOT NULL
    """,
    "appointments": """
        appointment_id VARCHAR PRIMARY KEY,
        patient_id VARCHAR NOT NULL,
        provider_id VARCHAR NOT NULL,
        week_start DATE NOT NULL,
        appointment_date DATE NOT NULL,
        appointment_status VARCHAR NOT NULL,
        is_same_day_addon BOOLEAN NOT NULL
    """,
    "encounters": """
        encounter_id VARCHAR PRIMARY KEY,
        appointment_id VARCHAR NOT NULL UNIQUE,
        direct_patient_minutes INTEGER NOT NULL,
        gross_charge DECIMAL(14, 2) NOT NULL,
        estimated_net_revenue DECIMAL(14, 2) NOT NULL
    """,
}


def ingest_generated_data() -> None:
    """Refresh the raw transactional healthcare tables."""

    with duckdb.connect(str(DATABASE_PATH)) as connection:

        connection.execute("BEGIN TRANSACTION")

        try:
            connection.execute("CREATE SCHEMA IF NOT EXISTS raw")

            results = {}

            for table_name, schema in TABLE_SCHEMAS.items():

                source_file = RAW_DATA_PATH / f"{table_name}.csv"

                if not source_file.is_file():
                    raise FileNotFoundError(
                        f"Missing generated dataset: {source_file}"
                    )

                connection.execute(
                    f"""
                    CREATE OR REPLACE TABLE raw.{table_name} (
                        {schema}
                    )
                    """
                )

                # Use a portable path and escape SQL string delimiters.
                sql_path = source_file.as_posix().replace("'", "''")

                # DuckDB bulk CSV loading is more suitable for
                # larger datasets than inserting records individually.
                connection.execute(
                    f"""
                    COPY raw.{table_name}
                    FROM '{sql_path}'
                    (FORMAT CSV, HEADER TRUE)
                    """
                )

                results[table_name] = connection.execute(
                    f"SELECT COUNT(*) FROM raw.{table_name}"
                ).fetchone()[0]

            connection.execute("COMMIT")

        except Exception:
            connection.execute("ROLLBACK")
            raise

        for table_name, count in results.items():
            print(f"raw.{table_name}: {count:,} records")

    print("\nTransactional data ingestion completed successfully.")


if __name__ == "__main__":
    ingest_generated_data()
