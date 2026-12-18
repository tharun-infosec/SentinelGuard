"""Unit tests for SentinelGuard dashboard database access."""

import hashlib
import sqlite3
import tempfile
import unittest

from contextlib import closing
from pathlib import Path

from automation.normalizer import normalize_alert
from automation.classifier import classify_alert

from automation.database import (
    connect_database,
    initialize_database,
    insert_alert,
)

from dashboard.data_access import (
    open_readonly_database,
    load_alerts,
)

from test_normalizer import sample_alert


class TestDashboardDataAccess(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.path = Path(directory.name) / "test.db"

        with closing(connect_database(self.path)) as conn:
            initialize_database(conn)

            raw = sample_alert()
            raw["id"] = "dashboard-test-001"

            alert = classify_alert(normalize_alert(raw))

            insert_alert(conn, alert)
            conn.commit()

    def checksum(self):
        return hashlib.sha256(
            self.path.read_bytes()
        ).hexdigest()

    def test_database_read_access(self):
        with open_readonly_database(self.path) as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM alerts"
            ).fetchone()[0]

            self.assertEqual(count, 1)

    def test_query_only_enabled(self):
        with open_readonly_database(self.path) as conn:
            enabled = conn.execute(
                "PRAGMA query_only"
            ).fetchone()[0]

            self.assertEqual(enabled, 1)

    def test_write_operation_blocked(self):
        with open_readonly_database(self.path) as conn:
            with self.assertRaises(sqlite3.OperationalError):
                conn.execute(
                    "UPDATE alerts SET status = 'resolved'"
                )

    def test_readonly_mode_enforced(self):
        with open_readonly_database(self.path) as conn:
            conn.execute("PRAGMA query_only = OFF")

            with self.assertRaises(sqlite3.OperationalError):
                conn.execute(
                    "UPDATE alerts SET status = 'resolved'"
                )

    def test_missing_database_rejected(self):
        missing = self.path.parent / "missing.db"

        with self.assertRaises(FileNotFoundError):
            with open_readonly_database(missing):
                pass

        self.assertFalse(missing.exists())

    def test_directory_path_rejected(self):
        with self.assertRaises(ValueError):
            with open_readonly_database(self.path.parent):
                pass

    def test_unsupported_schema_rejected(self):
        with closing(connect_database(self.path)) as conn:
            conn.execute("PRAGMA user_version = 999")
            conn.commit()

        with self.assertRaises(RuntimeError):
            with open_readonly_database(self.path):
                pass

    def test_load_alerts(self):
        alerts = load_alerts(self.path)

        self.assertEqual(len(alerts), 1)

        self.assertEqual(
            alerts.iloc[0]["alert_id"],
            "dashboard-test-001",
        )

        self.assertEqual(
            alerts.iloc[0]["status"],
            "new",
        )

    def test_expected_columns(self):
        alerts = load_alerts(self.path)

        required = {
            "fingerprint",
            "alert_id",
            "timestamp",
            "rule_id",
            "priority",
            "category",
            "status",
        }

        self.assertTrue(
            required.issubset(alerts.columns)
        )

        self.assertEqual(len(alerts.columns), 25)

    def test_empty_database(self):
        empty = self.path.parent / "empty.db"

        with closing(connect_database(empty)) as conn:
            initialize_database(conn)

        alerts = load_alerts(empty)

        self.assertTrue(alerts.empty)
        self.assertEqual(len(alerts.columns), 25)

    def test_database_checksum_unchanged(self):
        before = self.checksum()

        load_alerts(self.path)

        self.assertEqual(
            self.checksum(), before
        )

    def test_connection_closed_after_context(self):
        with open_readonly_database(self.path) as conn:
            conn.execute("SELECT 1")

        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
