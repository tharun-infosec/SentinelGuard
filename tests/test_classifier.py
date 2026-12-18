"""Unit tests for SentinelGuard classification policy."""

import unittest

from dataclasses import replace

from automation.normalizer import normalize_alert

from automation.classifier import (
    POLICY_VERSION,
    RULE_PROFILES,
    base_priority,
    classify_alert,
)

from test_normalizer import sample_alert


class TestClassifier(unittest.TestCase):

    def make_alert(self, rule_id="5710", level=5, **changes):
        raw = sample_alert()
        raw["rule"]["id"] = rule_id
        raw["rule"]["level"] = level

        return replace(normalize_alert(raw), **changes)

    def test_priority_boundaries(self):
        cases = {
            0: 4,
            4: 4,
            5: 3,
            7: 3,
            8: 2,
            11: 2,
            12: 1,
            16: 1,
        }

        for level, expected in cases.items():
            with self.subTest(level=level):
                self.assertEqual(
                    base_priority(level), expected
                )

    def test_ssh_invalid_user(self):
        result = classify_alert(self.make_alert())

        self.assertEqual(result.category, "authentication")
        self.assertEqual(result.event_type, "ssh_invalid_user")
        self.assertEqual(result.priority, "P3")
        self.assertEqual(result.severity, "medium")

    def test_ssh_correlation(self):
        result = classify_alert(
            self.make_alert("5712", 10)
        )

        self.assertEqual(result.category, "authentication")
        self.assertEqual(result.priority, "P2")
        self.assertEqual(result.severity, "high")

    def test_correlation_priority_floor(self):
        result = classify_alert(
            self.make_alert("5712", 5)
        )

        self.assertEqual(result.priority, "P2")

    def test_web_correlation(self):
        result = classify_alert(
            self.make_alert("31151", 10)
        )

        self.assertEqual(result.category, "web_security")
        self.assertEqual(result.priority, "P2")

    def test_sql_injection_signature(self):
        result = classify_alert(
            self.make_alert("31103", 7)
        )

        self.assertEqual(result.category, "web_security")
        self.assertEqual(
            result.event_type, "sql_injection_signature"
        )
        self.assertEqual(result.priority, "P3")

    def test_xss_signature(self):
        result = classify_alert(
            self.make_alert("31105", 6)
        )

        self.assertEqual(result.event_type, "xss_signature")
        self.assertEqual(result.priority, "P3")

    def test_web_signature_priority_floor(self):
        result = classify_alert(
            self.make_alert("31103", 3)
        )

        self.assertEqual(result.priority, "P3")

    def test_file_integrity_categories(self):
        cases = {
            "550": "file_modified",
            "553": "file_deleted",
            "554": "file_created",
        }

        for rule_id, event_type in cases.items():
            with self.subTest(rule_id=rule_id):
                result = classify_alert(
                    self.make_alert(rule_id, 7)
                )

                self.assertEqual(
                    result.category, "file_integrity"
                )
                self.assertEqual(
                    result.event_type, event_type
                )

    def test_sca_classification(self):
        for rule_id in ("19004", "19007", "19008", "19009"):
            with self.subTest(rule_id=rule_id):
                result = classify_alert(
                    self.make_alert(rule_id, 7)
                )

                self.assertEqual(
                    result.category, "security_configuration"
                )

    def test_infrastructure_classification(self):
        for rule_id in ("501", "502", "503", "506", "533"):
            with self.subTest(rule_id=rule_id):
                result = classify_alert(
                    self.make_alert(rule_id, 3)
                )

                self.assertEqual(
                    result.category, "infrastructure"
                )

    def test_suricata_lab_marker(self):
        result = classify_alert(
            self.make_alert(
                "86601", 3, signature_id="1000001"
            )
        )

        self.assertEqual(
            result.category, "network_detection"
        )
        self.assertEqual(
            result.event_type, "lab_test_marker"
        )
        self.assertEqual(result.priority, "P4")
        self.assertIn("lab test signature", result.reason)

    def test_other_suricata_signature(self):
        result = classify_alert(
            self.make_alert(
                "86601", 3, signature_id="2000001"
            )
        )

        self.assertEqual(
            result.event_type, "suricata_signature"
        )

    def test_critical_priority_not_downgraded(self):
        for rule_id in ("5712", "31103", "19007", "86601"):
            with self.subTest(rule_id=rule_id):
                result = classify_alert(
                    self.make_alert(rule_id, 15)
                )

                self.assertEqual(result.priority, "P1")
                self.assertEqual(result.severity, "critical")

    def test_group_based_fallback(self):
        cases = {
            "sca": "security_configuration",
            "syscheck": "file_integrity",
            "suricata": "network_detection",
            "sshd": "authentication",
            "web": "web_security",
        }

        for group, category in cases.items():
            with self.subTest(group=group):
                result = classify_alert(
                    self.make_alert(
                        "99999", 5, groups=(group,)
                    )
                )

                self.assertEqual(result.category, category)
                self.assertEqual(
                    result.event_type, "unmapped_rule"
                )

    def test_unknown_rule(self):
        result = classify_alert(
            self.make_alert("99999", 5, groups=())
        )

        self.assertEqual(result.category, "uncategorized")
        self.assertEqual(result.priority, "P3")

    def test_original_alert_preserved(self):
        original = self.make_alert("5712", 5)
        result = classify_alert(original)

        self.assertEqual(result.alert, original)
        self.assertEqual(result.alert.rule_level, 5)
        self.assertEqual(result.priority, "P2")

    def test_policy_version(self):
        result = classify_alert(self.make_alert())

        self.assertEqual(
            result.policy_version, POLICY_VERSION
        )

    def test_flattened_dictionary(self):
        result = classify_alert(self.make_alert())
        record = result.to_dict()

        self.assertEqual(record["rule_id"], "5710")
        self.assertEqual(record["priority"], "P3")
        self.assertEqual(record["rule_level"], 5)
        self.assertIn("fingerprint", record)
        self.assertNotIn("alert", record)

    def test_all_mapped_rules(self):
        self.assertEqual(len(RULE_PROFILES), 19)

        for rule_id in RULE_PROFILES:
            with self.subTest(rule_id=rule_id):
                result = classify_alert(
                    self.make_alert(rule_id, 5)
                )

                self.assertNotEqual(
                    result.category, "uncategorized"
                )
                self.assertTrue(result.recommendation)
                self.assertTrue(result.reason)

    def test_deterministic_classification(self):
        alert = self.make_alert()

        self.assertEqual(
            classify_alert(alert),
            classify_alert(alert)
        )


if __name__ == "__main__":
    unittest.main()
