
"""
Inspect the structure of the synthetic healthcare reference workbook.

This utility supports initial source data discovery by identifying
worksheets, column headers, worksheet dimensions and sample records
before downstream ingestion and data modeling.
"""

from pathlib import Path

from openpyxl import load_workbook


# Resolve paths relative to the repository rather than a specific computer.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

SOURCE_FILE = (
    PROJECT_ROOT
    / "data"
    / "reference"
    / "Facktor_Synthetic_Health_Center_Operations.xlsx"
)


def inspect_workbook(file_path: Path) -> None:
    """Display worksheet metadata and sample records for source discovery."""

    if not file_path.is_file():
        raise FileNotFoundError(f"Source workbook not found: {file_path}")

    # Read-only mode reduces memory usage for larger source workbooks.
    workbook = load_workbook(
        filename=file_path,
        read_only=True,
        data_only=True,
    )

    try:
        print(f"\nSource workbook: {file_path.name}")
        print(f"Total worksheets: {len(workbook.sheetnames)}")

        for worksheet in workbook.worksheets:
            print("\n" + "=" * 70)
            print(f"Worksheet: {worksheet.title}")
            print(f"Worksheet rows: {worksheet.max_row}")
            print(f"Worksheet columns: {worksheet.max_column}")

            # Preview the header and first two records without loading
            # the entire worksheet into memory.
            rows = worksheet.iter_rows(
                min_row=1,
                max_row=3,
                values_only=True,
            )

            headers = next(rows, ())

            print("\nColumn headers:")
            print(list(headers))

            print("\nSample records:")

            for row in rows:
                print(list(row))

    finally:
        # Ensure the workbook is closed even if processing fails.
        workbook.close()


if __name__ == "__main__":
    inspect_workbook(SOURCE_FILE)
