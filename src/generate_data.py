
"""
Generate synthetic healthcare transactional data from weekly benchmarks.

The generator preserves provider-week appointment outcomes, distinct
patient counts, clinical service hours and estimated financial totals.

All patient identifiers and individual encounter details are fictional.
"""

import csv
import random
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "dbt_healthcare" / "dev.duckdb"
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw"

# A fixed seed makes the generated dataset reproducible.
RANDOM_SEED = 42
PATIENTS_PER_PROVIDER = 250


def allocate_total(total: int, weights: list[int]) -> list[int]:
    """Distribute an integer total across records without rounding loss."""

    if total < 0:
        raise ValueError("Cannot allocate a negative total.")

    if not weights:
        if total != 0:
            raise ValueError("Cannot allocate a nonzero total to zero records.")
        return []

    total_weight = sum(weights)

    allocations = [
        total * weight // total_weight
        for weight in weights
    ]

    # Distribute remaining units so allocated values exactly equal the source.
    remainder = total - sum(allocations)

    for index in range(remainder):
        allocations[index] += 1

    return allocations


def write_csv(
    file_name: str,
    headers: list[str],
    records: list[tuple],
) -> None:
    """Write generated records to a reproducible CSV source file."""

    RAW_DATA_PATH.mkdir(parents=True, exist_ok=True)

    file_path = RAW_DATA_PATH / file_name

    with file_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(records)

    print(f"Generated {file_name}: {len(records):,} records")


def generate_data() -> None:
    """Generate patient, appointment and encounter-level records."""

    rng = random.Random(RANDOM_SEED)

    patients = []
    appointments = []
    encounters = []

    with duckdb.connect(str(DATABASE_PATH), read_only=True) as connection:

        provider_ids = connection.execute(
            """
            SELECT provider_id
            FROM raw.reference_provider
            ORDER BY provider_id
            """
        ).fetchall()

        provider_weeks = connection.execute(
            """
            SELECT
                provider_id,
                week_start,
                completed_visits,
                no_shows,
                late_cancellations,
                same_day_addons,
                unique_patients,
                direct_patient_hours,
                gross_charges,
                estimated_net_revenue
            FROM raw.reference_provider_week
            ORDER BY provider_id, week_start
            """
        ).fetchall()

    # Create a fictional patient population associated with each provider.
    # Patients may appear across multiple weeks.
    patient_pools = {}

    for (provider_id,) in provider_ids:

        pool = []

        for _ in range(PATIENTS_PER_PROVIDER):
            patient_id = f"PT{len(patients) + 1:06d}"

            patients.append((patient_id, provider_id))
            pool.append(patient_id)

        patient_pools[provider_id] = pool

    # Expand every provider-week into individual appointments.
    for (
        provider_id,
        week_start,
        completed,
        no_shows,
        cancellations,
        addons,
        unique_patients,
        direct_hours,
        gross_charges,
        net_revenue,
    ) in provider_weeks:

        pool = patient_pools[provider_id]

        if not 0 <= unique_patients <= min(completed, len(pool)):
            raise ValueError(
                f"Invalid patient count for {provider_id}, {week_start}"
            )

        if completed > 0 and unique_patients == 0:
            raise ValueError("Completed visits require at least one patient.")

        # Modeling assumption: same-day add-ons are completed appointments.
        if not 0 <= addons <= completed:
            raise ValueError(
                f"Invalid add-on count for {provider_id}, {week_start}"
            )

        # Preserve the number of distinct patients with completed visits.
        completed_patient_ids = rng.sample(pool, unique_patients)

        if completed > unique_patients:
            completed_patient_ids.extend(
                rng.choices(
                    completed_patient_ids,
                    k=completed - unique_patients,
                )
            )

        rng.shuffle(completed_patient_ids)

        # Convert financial totals to integer cents and service hours
        # to integer minutes to avoid cumulative rounding errors.
        gross_cents = int(gross_charges * 100)
        net_cents = int(net_revenue * 100)

        direct_minutes = int(
            (Decimal(str(direct_hours)) * 60).quantize(
                Decimal("1"),
                rounding=ROUND_HALF_UP,
            )
        )

        financial_weights = [
            rng.randint(70, 130) for _ in range(completed)
        ]

        duration_weights = [
            rng.randint(80, 120) for _ in range(completed)
        ]

        charge_amounts = allocate_total(gross_cents, financial_weights)
        revenue_amounts = allocate_total(net_cents, financial_weights)
        service_minutes = allocate_total(direct_minutes, duration_weights)

        statuses = (
            ["completed"] * completed
            + ["no_show"] * no_shows
            + ["late_cancel"] * cancellations
        )

        for index, status in enumerate(statuses):

            appointment_id = f"AP{len(appointments) + 1:07d}"

            # Assign appointments to a synthetic weekday within the
            # reporting week. Actual time-of-day schedules are not modeled.
            appointment_date = week_start + timedelta(
                days=rng.randint(0, 4)
            )

            is_addon = index < addons

            if status == "completed":
                patient_id = completed_patient_ids[index]
            else:
                patient_id = rng.choice(pool)

            appointments.append(
                (
                    appointment_id,
                    patient_id,
                    provider_id,
                    week_start,
                    appointment_date,
                    status,
                    is_addon,
                )
            )

            # A completed appointment produces one clinical encounter.
            if status == "completed":

                encounter_id = f"EN{len(encounters) + 1:07d}"

                encounters.append(
                    (
                        encounter_id,
                        appointment_id,
                        service_minutes[index],
                        Decimal(charge_amounts[index]) / 100,
                        Decimal(revenue_amounts[index]) / 100,
                    )
                )

    write_csv(
        "patients.csv",
        ["patient_id", "assigned_provider_id"],
        patients,
    )

    write_csv(
        "appointments.csv",
        [
            "appointment_id",
            "patient_id",
            "provider_id",
            "week_start",
            "appointment_date",
            "appointment_status",
            "is_same_day_addon",
        ],
        appointments,
    )

    write_csv(
        "encounters.csv",
        [
            "encounter_id",
            "appointment_id",
            "direct_patient_minutes",
            "gross_charge",
            "estimated_net_revenue",
        ],
        encounters,
    )

    print("\nSynthetic data generation completed successfully.")


if __name__ == "__main__":
    generate_data()
