
"""
Orchestrate the end-to-end healthcare analytics platform.

The pipeline executes source ingestion, deterministic synthetic
data generation, reconciliation, dbt transformations, automated
data quality testing, documentation and reporting exports.

Execution stops immediately if a required processing step fails.
"""

import logging
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DBT_PROJECT = PROJECT_ROOT / "dbt_healthcare"
DATABASE_PATH = DBT_PROJECT / "dev.duckdb"

PROFILE_TEMPLATE = DBT_PROJECT / "profiles.example.yml"
LOG_DIRECTORY = PROJECT_ROOT / "logs"


def configure_logging() -> None:
    """Configure pipeline-level execution logging."""

    LOG_DIRECTORY.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(
                LOG_DIRECTORY / "pipeline.log",
                encoding="utf-8",
            ),
        ],
    )


def run_step(
    name: str,
    command: list[str],
    working_directory: Path,
    environment: dict[str, str],
) -> None:
    """Execute a required pipeline step and record its duration."""

    start_time = perf_counter()

    logging.info("START: %s", name)

    try:
        # A nonzero subprocess exit code immediately fails the pipeline.
        subprocess.run(
            command,
            cwd=working_directory,
            env=environment,
            check=True,
        )

    except subprocess.CalledProcessError as error:
        logging.error(
            "FAILED: %s (exit code %s)",
            name,
            error.returncode,
        )
        raise

    logging.info(
        "PASS: %s (%.2f seconds)",
        name,
        perf_counter() - start_time,
    )


def run_pipeline() -> None:
    """Execute the complete analytics platform in dependency order."""

    configure_logging()

    pipeline_start = perf_counter()

    environment = os.environ.copy()
    environment["HEALTHCARE_DUCKDB_PATH"] = DATABASE_PATH.as_posix()

    # Prefer the dbt executable installed alongside the active Python
    # interpreter to avoid accidentally using another environment.
    executable_name = "dbt.exe" if os.name == "nt" else "dbt"

    local_dbt = Path(sys.executable).with_name(executable_name)

    dbt_executable = (
        str(local_dbt)
        if local_dbt.is_file()
        else shutil.which("dbt")
    )

    if dbt_executable is None:
        raise RuntimeError("dbt executable not found.")

    logging.info("Healthcare analytics pipeline initialized.")

    python_steps = [
        ("Ingest reference workbook", "ingest_reference.py"),
        ("Validate reference data", "validate_reference.py"),
        ("Generate clinical transactions", "generate_data.py"),
        ("Ingest clinical transactions", "ingest_generated.py"),
        ("Reconcile clinical transactions", "reconcile_generated.py"),
        ("Generate financial and workforce data", "generate_finance.py"),
    ]

    # Use the current Python interpreter to maintain consistency
    # with the active virtual environment.
    for step_name, script_name in python_steps:

        run_step(
            step_name,
            [sys.executable, str(PROJECT_ROOT / "src" / script_name)],
            PROJECT_ROOT,
            environment,
        )

    # Create an isolated dbt profile for this pipeline execution.
    # The user's existing personal dbt configuration remains untouched.
    with tempfile.TemporaryDirectory() as profile_directory:

        profile_path = Path(profile_directory) / "profiles.yml"

        shutil.copyfile(PROFILE_TEMPLATE, profile_path)

        run_step(
            "Build and test dbt models",
            [
                dbt_executable,
                "build",
                "--profiles-dir",
                profile_directory,
            ],
            DBT_PROJECT,
            environment,
        )

        run_step(
            "Generate dbt documentation",
            [
                dbt_executable,
                "docs",
                "generate",
                "--profiles-dir",
                profile_directory,
            ],
            DBT_PROJECT,
            environment,
        )

    # Reporting exports are produced only after dbt tests pass.
    run_step(
        "Export reporting datasets",
        [sys.executable, str(PROJECT_ROOT / "src" / "export_marts.py")],
        PROJECT_ROOT,
        environment,
    )

    logging.info(
        "PIPELINE COMPLETED SUCCESSFULLY (%.2f seconds)",
        perf_counter() - pipeline_start,
    )


if __name__ == "__main__":
    run_pipeline()
