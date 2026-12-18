"""Unit tests for SentinelGuard dashboard filtering."""

import unittest

import pandas as pd

from dashboard.filters import filter_alerts


class DashboardFilterTests(unittest.TestCase):

    def setUp(self):
        self.alerts = pd.DataFrame({
            "alert_id": ["alert-001", "alert-002", "alert-003"],
            "rule_id": ["5712", "31151", "86601"],
            "description": [
                "SSH authentication failures",
                "Multiple web errors",
                "Suricata HTTP test marker",
            ],
            "source_ip": [
                "172.19.0.4",
                "172.19.0.5",
                None,
            ],
            "destination_ip": [
                None,
                "172.19.0.3",
                "172.19.0.3",
            ],
            "agent_name": [
                "sentinelguard-endpoint",
                "sentinelguard-endpoint",
                "sentinelguard-collector",
            ],
            "event_type": [
                "ssh_correlation",
                "web_error_correlation",
                "lab_test_marker",
            ],
            "category": [
                "authentication",
                "web_security",
                "network_detection",
            ],
            "priority": ["P2", "P2", "P4"],
            "status": ["resolved", "new", "new"],
        })

    def test_no_filters(self):
        result = filter_alerts(self.alerts)
        self.assertEqual(len(result), 3)

    def test_priority_filter(self):
        result = filter_alerts(
            self.alerts, priorities=["P2"]
        )
        self.assertEqual(len(result), 2)

    def test_category_filter(self):
        result = filter_alerts(
            self.alerts,
            categories=["network_detection"],
        )
        self.assertEqual(
            result["rule_id"].tolist(), ["86601"]
        )

    def test_agent_filter(self):
        result = filter_alerts(
            self.alerts,
            agents=["sentinelguard-collector"],
        )
        self.assertEqual(len(result), 1)

    def test_status_filter(self):
        result = filter_alerts(
            self.alerts, statuses=["resolved"]
        )
        self.assertEqual(
            result["rule_id"].tolist(), ["5712"]
        )

    def test_multiple_values_or_logic(self):
        result = filter_alerts(
            self.alerts,
            categories=["authentication", "web_security"],
        )
        self.assertEqual(len(result), 2)

    def test_combined_filters_and_logic(self):
        result = filter_alerts(
            self.alerts,
            priorities=["P2"],
            statuses=["new"],
        )
        self.assertEqual(
            result["rule_id"].tolist(), ["31151"]
        )

    def test_rule_id_search(self):
        result = filter_alerts(
            self.alerts, search="5712"
        )
        self.assertEqual(len(result), 1)

    def test_case_insensitive_search(self):
        result = filter_alerts(
            self.alerts, search="SURICATA"
        )
        self.assertEqual(
            result["rule_id"].tolist(), ["86601"]
        )

    def test_literal_search(self):
        result = filter_alerts(
            self.alerts, search=".*"
        )
        self.assertTrue(result.empty)

    def test_search_whitespace(self):
        result = filter_alerts(
            self.alerts, search="  5712  "
        )
        self.assertEqual(len(result), 1)

    def test_no_matching_results(self):
        result = filter_alerts(
            self.alerts, search="nonexistent-99999"
        )
        self.assertTrue(result.empty)

    def test_search_with_missing_values(self):
        result = filter_alerts(
            self.alerts, search="172.19.0.3"
        )
        self.assertEqual(len(result), 2)

    def test_search_and_priority(self):
        result = filter_alerts(
            self.alerts,
            priorities=["P2"],
            search="Suricata",
        )
        self.assertTrue(result.empty)

    def test_empty_dataframe(self):
        result = filter_alerts(
            self.alerts.iloc[0:0],
            search="SSH",
        )
        self.assertTrue(result.empty)

    def test_original_dataframe_unchanged(self):
        original = self.alerts.copy(deep=True)

        result = filter_alerts(
            self.alerts, priorities=["P2"]
        )

        result.loc[:, "status"] = "investigating"

        pd.testing.assert_frame_equal(
            self.alerts, original
        )


if __name__ == "__main__":
    unittest.main()
