"""Unit tests for SentinelGuard SQLite storage."""

import json
import sqlite3
import tempfile
import unittest

from dataclasses import replace
from pathlib import Path

from automation.normalizer import normalize_alert
from automation.classifier import classify_alert

from automation.database import (
    SCHEMA_VERSION,
    connect_database,
    initialize_database,
    insert_alert,
    count_alerts,
    get_alert,
    get_priority_counts,
    get_category_counts,
)

from test_normalizer import sample_alert


class TestDatabase(unittest.TestCase):

    def setUp(self):
        self.conn = connect_database(":memory:")
        self.addCleanup(self.conn.close)
        initialize_database(self.conn)

    def make_alert(
        self,
        alert_id="synthetic-001",
        rule_id="5710",
        level=5,
    ):
        raw = sample_alert()
        raw["id"] = alert_id
        raw["rule"]["id"] = rule_id
        raw["rule"]["level"] = level

        return classify_alert(normalize_alert(raw))

    def test_schema_version(self):
        version = self.conn.execute(
            "PRAGMA user_version"
        ).fetchone()[0]

        self.assertEqual(version, SCHEMA_VERSION)

    def test_foreign_keys_enabled(self):
        enabled = self.conn.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0]

        self.assertEqual(enabled, 1)

    def test_empty_database(self):
        self.assertEqual(count_alerts(self.conn), 0)

    def test_insert_alert(self):
        result = insert_alert(
            self.conn, self.make_alert()
        )

        self.assertTrue(result)
        self.assertEqual(count_alerts(self.conn), 1)

    def test_duplicate_prevention(self):
        alert = self.make_alert()

        self.assertTrue(insert_alert(self.conn, alert))
        self.assertFalse(insert_alert(self.conn, alert))
        self.assertEqual(count_alerts(self.conn), 1)

    def test_distinct_alerts(self):
        first = self.make_alert("synthetic-001")
        second = self.make_alert("synthetic-002")

        self.assertTrue(insert_alert(self.conn, first))
        self.assertTrue(insert_alert(self.conn, second))
        self.assertEqual(count_alerts(self.conn), 2)

    def test_retrieve_alert(self):
        alert = self.make_alert()

        insert_alert(self.conn, alert)

        stored = get_alert(
            self.conn, alert.alert.fingerprint
        )

        self.assertIsNotNone(stored)
        self.assertEqual(stored["rule_id"], "5710")
        self.assertEqual(stored["priority"], "P3")
        self.assertEqual(stored["rule_level"], 5)

    def test_missing_alert(self):
        self.assertIsNone(
            get_alert(self.conn, "nonexistent")
        )

    def test_default_status(self):
        alert = self.make_alert()
        insert_alert(self.conn, alert)

        stored = get_alert(
            self.conn, alert.alert.fingerprint
        )

        self.assertEqual(stored["status"], "new")
        self.assertTrue(stored["ingested_at"])

    def test_json_fields(self):
        alert = self.make_alert()
        insert_alert(self.conn, alert)

        stored = get_alert(
            self.conn, alert.alert.fingerprint
        )

        self.assertEqual(
            json.loads(stored["groups_json"]),
            list(alert.alert.groups),
        )

        self.assertEqual(
            json.loads(stored["mitre_ids_json"]),
            list(alert.alert.mitre_ids),
        )

    def test_nullable_ip_fields(self):
        alert = self.make_alert()

        normalized = replace(
            alert.alert,
            source_ip=None,
            destination_ip=None,
        )

        alert = classify_alert(normalized)
        insert_alert(self.conn, alert)

        stored = get_alert(
            self.conn, alert.alert.fingerprint
        )

        self.assertIsNone(stored["source_ip"])
        self.assertIsNone(stored["destination_ip"])

    def test_priority_counts(self):
        cases = [
            ("a1", "5710", 5),
            ("a2", "5712", 10),
            ("a3", "86601", 3),
            ("a4", "5710", 15),
        ]

        for alert_id, rule_id, level in cases:
            insert_alert(
                self.conn,
                self.make_alert(
                    alert_id, rule_id, level
                ),
            )

        self.assertEqual(
            get_priority_counts(self.conn),
            {"P1": 1, "P2": 1, "P3": 1, "P4": 1},
        )

    def test_category_counts(self):
        insert_alert(
            self.conn,
            self.make_alert("a1", "5710", 5),
        )

        insert_alert(
            self.conn,
            self.make_alert("a2", "5712", 10),
        )

        insert_alert(
            self.conn,
            self.make_alert("a3", "31103", 7),
        )

        self.assertEqual(
            get_category_counts(self.conn),
            {
                "authentication": 2,
                "web_security": 1,
            },
        )

    def test_invalid_priority_constraint(self):
        alert = replace(
            self.make_alert(),
            priority="P9",
        )

        with self.assertRaises(sqlite3.IntegrityError):
            insert_alert(self.conn, alert)

    def test_severity_consistency_constraint(self):
        alert = replace(
            self.make_alert(),
            severity="critical",
        )

        with self.assertRaises(sqlite3.IntegrityError):
            insert_alert(self.conn, alert)

    def test_invalid_status_constraint(self):
        insert_alert(self.conn, self.make_alert())

        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "UPDATE alerts SET status = ?",
                ("invalid_status",),
            )

    def test_transaction_rollback(self):
        insert_alert(self.conn, self.make_alert())

        self.assertEqual(count_alerts(self.conn), 1)

        self.conn.rollback()

        self.assertEqual(count_alerts(self.conn), 0)

    def test_repeated_initialization(self):
        insert_alert(self.conn, self.make_alert())
        self.conn.commit()

        initialize_database(self.conn)

        self.assertEqual(count_alerts(self.conn), 1)

    def test_unsupported_schema_version(self):
        self.conn.execute("PRAGMA user_version = 999")

        with self.assertRaises(RuntimeError):
            initialize_database(self.conn)

    def test_parameterized_sql(self):
        text = "Example'; SELECT 1; --"

        alert = self.make_alert()

        normalized = replace(
            alert.alert,
            description=text,
        )

        alert = classify_alert(normalized)

        insert_alert(self.conn, alert)

        stored = get_alert(
            self.conn, alert.alert.fingerprint
        )

        self.assertEqual(stored["description"], text)
        self.assertEqual(count_alerts(self.conn), 1)

    def test_duplicate_preserves_status(self):
        alert = self.make_alert()
        insert_alert(self.conn, alert)

        self.conn.execute(
            "UPDATE alerts SET status = ? "
            "WHERE fingerprint = ?",
            ("investigating", alert.alert.fingerprint),
        )

        self.assertFalse(insert_alert(self.conn, alert))

        stored = get_alert(
            self.conn, alert.alert.fingerprint
        )

        self.assertEqual(
            stored["status"], "investigating"
        )

    def test_database_integrity(self):
        insert_alert(self.conn, self.make_alert())

        result = self.conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        self.assertEqual(result, "ok")

    def test_persistence_across_connections(self):
        alert = self.make_alert()

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.db"

            first = connect_database(path)

            try:
                initialize_database(first)
                insert_alert(first, alert)
                first.commit()
            finally:
                first.close()

            second = connect_database(path)

            try:
                initialize_database(second)

                self.assertEqual(count_alerts(second), 1)

                self.assertFalse(
                    insert_alert(second, alert)
                )

                stored = get_alert(
                    second, alert.alert.fingerprint
                )

                self.assertEqual(
                    stored["alert_id"], "synthetic-001"
                )

                self.assertEqual(
                    count_alerts(second), 1
                )

            finally:
                second.close()


if __name__ == "__main__":
    unittest.main()
