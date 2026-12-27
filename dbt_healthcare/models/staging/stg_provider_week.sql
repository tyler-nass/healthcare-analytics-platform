
-- Grain: one row per provider per reporting week.
-- Preserve operational benchmarks, capacity and access measurements.

SELECT
    provider_id,
    provider_name,
    week_start,
    clinic,
    region,
    service_line,
    clinical_fte,
    scheduled_clinical_hours,
    available_slots,
    scheduled_appointments,
    completed_visits,
    no_shows,
    late_cancellations,
    same_day_addons,
    unique_patients,
    direct_patient_hours,
    documentation_hours,
    avg_documentation_lag_hours,
    third_next_available_days,
    new_patient_wait_days,
    gross_charges,
    estimated_net_revenue

FROM {{ source('raw', 'reference_provider_week') }}
