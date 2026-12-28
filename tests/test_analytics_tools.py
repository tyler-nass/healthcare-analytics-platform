"""
Deterministic tests for the healthcare analytics tool layer.

These tests validate warehouse-backed calculations and input
restrictions without requiring an LLM or paid API access.
"""

import unittest

from src.analytics_tools import get_metrics


class TestAnalyticsTools(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Retrieve reusable benchmark data once for the test suite."""

        cls.annual = get_metrics()["records"][0]

        cls.clinics = get_metrics(
            group_by="clinic"
        )["records"]

        cls.eastside_h1 = get_metrics(
            clinic="Eastside",
            period="h1"
        )["records"][0]

        cls.eastside_h2 = get_metrics(
            clinic="Eastside",
            period="h2"
        )["records"][0]

    def test_annual_record_counts(self):
        """Confirm the expected organization-wide reporting volume."""

        self.assertEqual(
            self.annual["provider_weeks"], 1040
        )

        self.assertEqual(
            self.annual["providers"], 20
        )

        self.assertEqual(
            self.annual["completed_visits"], 32883
        )

        self.assertEqual(
            self.annual["total_appointments"], 38590
        )

    def test_appointment_metrics(self):
        """Reconcile validated operational performance measures."""

        expected = {
            "available_slots": 44244,
            "slot_utilization_pct": 85.48,
            "kept_rate_pct": 85.21,
            "no_show_rate_pct": 9.36,
        }

        for metric, value in expected.items():
            with self.subTest(metric=metric):
                self.assertAlmostEqual(
                    self.annual[metric], value, places=2
                )

    def test_workforce_metrics(self):
        """Validate productivity and workforce calculations."""

        expected = {
            "direct_patient_hours": 17560.60,
            "paid_hours": 38384.20,
            "productivity_pct": 45.75,
            "productivity_target_pct": 55.00,
            "additional_direct_hours_needed": 3550.71,
            "payroll_cost": 3728567.00,
        }

        for metric, value in expected.items():
            with self.subTest(metric=metric):
                self.assertAlmostEqual(
                    self.annual[metric], value, places=2
                )

    def test_financial_metrics(self):
        """Validate financial measures against known benchmarks."""

        expected = {
            "estimated_net_revenue": 6621174.82,
            "revenue_budget": 6953037.52,
            "revenue_variance": -331862.70,
            "amount_collected": 5694742.70,
            "outstanding_reimbursement": 926432.12,
            "collection_rate_pct": 86.01,
        }

        for metric, value in expected.items():
            with self.subTest(metric=metric):
                self.assertAlmostEqual(
                    self.annual[metric], value, places=2
                )

    def test_clinic_reconciliation(self):
        """Confirm that additive clinic metrics reconcile to totals."""

        self.assertEqual(len(self.clinics), 5)

        # Each clinic should appear exactly once.
        clinic_names = {
            record["reporting_group"]
            for record in self.clinics
        }

        self.assertEqual(len(clinic_names), 5)

        additive_metrics = [
            "provider_weeks",
            "completed_visits",
            "total_appointments",
            "available_slots",
            "direct_patient_hours",
            "paid_hours",
            "payroll_cost",
            "estimated_net_revenue",
            "revenue_budget",
            "revenue_variance",
            "amount_collected",
            "outstanding_reimbursement",
        ]

        for metric in additive_metrics:
            with self.subTest(metric=metric):

                clinic_total = sum(
                    record[metric]
                    for record in self.clinics
                )

                self.assertAlmostEqual(
                    clinic_total,
                    self.annual[metric],
                    places=2,
                )

    def test_eastside_access_scenario(self):
        """Validate the embedded Eastside operational scenario."""

        h1 = self.eastside_h1
        h2 = self.eastside_h2

        self.assertEqual(h1["provider_weeks"], 104)
        self.assertEqual(h2["provider_weeks"], 104)

        self.assertAlmostEqual(
            h1["avg_third_next_available_days"],
            6.35,
            places=2,
        )

        self.assertAlmostEqual(
            h2["avg_third_next_available_days"],
            13.85,
            places=2,
        )

        # Productivity improves while appointment access deteriorates.
        self.assertGreater(
            h2["productivity_pct"],
            h1["productivity_pct"],
        )

        self.assertGreater(
            h2["avg_new_patient_wait_days"],
            h1["avg_new_patient_wait_days"],
        )

        self.assertLess(
            h2["available_slots"],
            h1["available_slots"],
        )

    def test_invalid_parameters(self):
        """Confirm unsupported inputs are rejected."""

        invalid_requests = [
            {"clinic": "InvalidClinic"},
            {"period": "2027"},
            {"group_by": "patient"},
            {"clinic": "' OR 1=1 --"},
        ]

        for arguments in invalid_requests:
            with self.subTest(arguments=arguments):
                with self.assertRaises(ValueError):
                    get_metrics(**arguments)

    def test_data_provenance(self):
        """Confirm successful results include required metadata."""

        result = get_metrics()

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["grain"], "provider-week")

        self.assertEqual(
            result["data_classification"],
            "Synthetic healthcare data",
        )

        self.assertEqual(
            set(result["source_models"]),
            {
                "mart_provider_week",
                "mart_workforce_week",
                "mart_financial_week",
            },
        )


if __name__ == "__main__":
    unittest.main()