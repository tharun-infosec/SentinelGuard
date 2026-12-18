"""Unit tests for SentinelGuard alert normalization."""

import unittest

from copy import deepcopy
from dataclasses import FrozenInstanceError

from automation.normalizer import (
    NormalizationError,
    normalize_alert,
)


def sample_alert():
    """Return a synthetic Wazuh SSH alert."""
    return {
        "id": "synthetic-001",
        "timestamp": "2026-12-04T10:30:08.522+0000",
        "manager": {
            "name": "wazuh.manager"
        },
        "rule": {
            "id": "5710",
            "level": 5,
            "description": "SSH invalid user",
            "groups": ["syslog", "sshd"],
            "mitre": {
                "id": ["T1110.001"]
            },
        },
        "agent": {
            "id": "002",
            "name": "sentinelguard-endpoint"
        },
        "decoder": {
            "name": "sshd"
        },
        "location": "/var/log/auth.log",
        "data": {
            "srcip": "192.0.2.10"
        },
    }


class TestNormalizer(unittest.TestCase):

    def test_valid_ssh_alert(self):
        alert = normalize_alert(sample_alert())

        self.assertEqual(alert.alert_id, "synthetic-001")
        self.assertEqual(alert.rule_id, "5710")
        self.assertEqual(alert.rule_level, 5)
        self.assertEqual(alert.agent_id, "002")
        self.assertEqual(alert.source_ip, "192.0.2.10")
        self.assertEqual(alert.mitre_ids, ("T1110.001",))
        self.assertIsNone(alert.destination_ip)

    def test_suricata_alert(self):
        raw = sample_alert()

        raw["rule"]["id"] = "86601"
        raw["rule"]["level"] = 3
        raw["agent"]["id"] = "003"
        raw["data"] = {
            "src_ip": "192.0.2.20",
            "dest_ip": "192.0.2.30",
            "alert": {
                "signature_id": 1000001
            },
        }

        alert = normalize_alert(raw)

        self.assertEqual(alert.rule_id, "86601")
        self.assertEqual(alert.source_ip, "192.0.2.20")
        self.assertEqual(alert.destination_ip, "192.0.2.30")
        self.assertEqual(alert.signature_id, "1000001")

    def test_missing_optional_fields(self):
        raw = sample_alert()

        raw.pop("data")
        raw.pop("decoder")
        raw.pop("location")
        raw["rule"].pop("mitre")
        raw["rule"].pop("groups")

        alert = normalize_alert(raw)

        self.assertIsNone(alert.source_ip)
        self.assertIsNone(alert.destination_ip)
        self.assertIsNone(alert.signature_id)
        self.assertEqual(alert.decoder, "unknown")
        self.assertEqual(alert.location, "unknown")
        self.assertEqual(alert.groups, ())
        self.assertEqual(alert.mitre_ids, ())

    def test_missing_required_id(self):
        raw = sample_alert()
        raw.pop("id")

        with self.assertRaises(NormalizationError):
            normalize_alert(raw)

    def test_missing_manager(self):
        raw = sample_alert()
        raw.pop("manager")

        with self.assertRaises(NormalizationError):
            normalize_alert(raw)

    def test_invalid_alert_object(self):
        with self.assertRaises(NormalizationError):
            normalize_alert(["invalid"])

    def test_invalid_rule_level(self):
        for level in (-1, 17, True, "invalid", None, 3.5):
            with self.subTest(level=level):
                raw = sample_alert()
                raw["rule"]["level"] = level

                with self.assertRaises(NormalizationError):
                    normalize_alert(raw)

    def test_numeric_string_rule_level(self):
        raw = sample_alert()
        raw["rule"]["level"] = "7"

        self.assertEqual(normalize_alert(raw).rule_level, 7)

    def test_invalid_ip(self):
        raw = sample_alert()
        raw["data"]["srcip"] = "999.999.999.999"

        self.assertIsNone(normalize_alert(raw).source_ip)

    def test_ipv6_address(self):
        raw = sample_alert()
        raw["data"]["srcip"] = "2001:0db8::1"

        self.assertEqual(
            normalize_alert(raw).source_ip,
            "2001:db8::1"
        )

    def test_flow_ip_fallback(self):
        raw = sample_alert()
        raw["data"] = {
            "srcip": "invalid",
            "flow": {
                "src_ip": "192.0.2.40",
                "dest_ip": "192.0.2.50"
            }
        }

        alert = normalize_alert(raw)

        self.assertEqual(alert.source_ip, "192.0.2.40")
        self.assertEqual(alert.destination_ip, "192.0.2.50")

    def test_timestamp_conversion(self):
        raw = sample_alert()
        raw["timestamp"] = "2026-12-04T16:00:08.522+05:30"

        self.assertEqual(
            normalize_alert(raw).timestamp,
            "2026-12-04T10:30:08.522+00:00"
        )

    def test_invalid_timestamp(self):
        raw = sample_alert()
        raw["timestamp"] = "invalid-date"

        with self.assertRaises(NormalizationError):
            normalize_alert(raw)

    def test_timestamp_without_timezone(self):
        raw = sample_alert()
        raw["timestamp"] = "2026-12-04T10:30:08"

        with self.assertRaises(NormalizationError):
            normalize_alert(raw)

    def test_duplicate_fingerprint(self):
        raw = sample_alert()

        first = normalize_alert(raw)
        second = normalize_alert(deepcopy(raw))

        self.assertEqual(first.fingerprint, second.fingerprint)
        self.assertEqual(len(first.fingerprint), 64)

    def test_distinct_alert_fingerprint(self):
        raw = sample_alert()
        first = normalize_alert(raw)

        raw["id"] = "synthetic-002"
        second = normalize_alert(raw)

        self.assertNotEqual(
            first.fingerprint,
            second.fingerprint
        )

    def test_distinct_manager_fingerprint(self):
        raw = sample_alert()
        first = normalize_alert(raw)

        raw["manager"]["name"] = "another-manager"
        second = normalize_alert(raw)

        self.assertNotEqual(
            first.fingerprint,
            second.fingerprint
        )

    def test_duplicate_groups_removed(self):
        raw = sample_alert()
        raw["rule"]["groups"] = [
            "sshd", "sshd", "", None, "syslog"
        ]

        self.assertEqual(
            normalize_alert(raw).groups,
            ("sshd", "syslog")
        )

    def test_input_not_modified(self):
        raw = sample_alert()
        original = deepcopy(raw)

        normalize_alert(raw)

        self.assertEqual(raw, original)

    def test_immutable_record(self):
        alert = normalize_alert(sample_alert())

        with self.assertRaises(FrozenInstanceError):
            alert.rule_level = 15

    def test_dictionary_conversion(self):
        alert = normalize_alert(sample_alert())
        result = alert.to_dict()

        self.assertIsInstance(result, dict)
        self.assertEqual(result["alert_id"], "synthetic-001")
        self.assertEqual(result["fingerprint"], alert.fingerprint)


if __name__ == "__main__":
    unittest.main()
