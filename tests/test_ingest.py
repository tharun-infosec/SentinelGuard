"""Integration tests for SentinelGuard alert ingestion."""

import io
import json
import unittest

from contextlib import redirect_stderr
from unittest.mock import patch

from automation.database import (
    connect_database,
    initialize_database,
    count_alerts,
    get_alert,
)

from automation.normalizer import normalize_alert
from automation.ingest import ingest_stream

from test_normalizer import sample_alert


class TestIngestion(unittest.TestCase):

    def setUp(self):
        self.conn = connect_database(":memory:")
        self.addCleanup(self.conn.close)
        initialize_database(self.conn)

    def make_line(self, alert_id="synthetic-001"):
        raw = sample_alert()
        raw["id"] = alert_id

        return json.dumps(raw) + "\n"

    def test_valid_alert(self):
        stats = ingest_stream(
            self.conn, [self.make_line()]
        )

        self.assertEqual(stats.total, 1)
        self.assertEqual(stats.inserted, 1)
        self.assertEqual(stats.duplicates, 0)
        self.assertEqual(stats.rejected, 0)
        self.assertEqual(count_alerts(self.conn), 1)

    def test_multiple_alerts(self):
        lines = [
            self.make_line("a1"),
            self.make_line("a2"),
            self.make_line("a3"),
        ]

        stats = ingest_stream(self.conn, lines)

        self.assertEqual(stats.total, 3)
        self.assertEqual(stats.inserted, 3)
        self.assertEqual(count_alerts(self.conn), 3)

    def test_duplicate_in_same_batch(self):
        line = self.make_line()

        stats = ingest_stream(
            self.conn, [line, line]
        )

        self.assertEqual(stats.total, 2)
        self.assertEqual(stats.inserted, 1)
        self.assertEqual(stats.duplicates, 1)
        self.assertEqual(count_alerts(self.conn), 1)

    def test_duplicate_across_batches(self):
        line = self.make_line()

        first = ingest_stream(self.conn, [line])
        second = ingest_stream(self.conn, [line])

        self.assertEqual(first.inserted, 1)
        self.assertEqual(second.inserted, 0)
        self.assertEqual(second.duplicates, 1)
        self.assertEqual(count_alerts(self.conn), 1)

    def test_malformed_json(self):
        with redirect_stderr(io.StringIO()):
            stats = ingest_stream(
                self.conn, ["not valid json\n"]
            )

        self.assertEqual(stats.total, 1)
        self.assertEqual(stats.rejected, 1)
        self.assertEqual(stats.inserted, 0)
        self.assertEqual(count_alerts(self.conn), 0)

    def test_missing_required_field(self):
        raw = sample_alert()
        del raw["id"]

        with redirect_stderr(io.StringIO()):
            stats = ingest_stream(
                self.conn, [json.dumps(raw)]
            )

        self.assertEqual(stats.rejected, 1)
        self.assertEqual(count_alerts(self.conn), 0)

    def test_mixed_valid_and_invalid_records(self):
        lines = [
            self.make_line("a1"),
            "invalid json\n",
            self.make_line("a2"),
            self.make_line("a1"),
        ]

        with redirect_stderr(io.StringIO()):
            stats = ingest_stream(self.conn, lines)

        self.assertEqual(stats.total, 4)
        self.assertEqual(stats.inserted, 2)
        self.assertEqual(stats.rejected, 1)
        self.assertEqual(stats.duplicates, 1)
        self.assertEqual(count_alerts(self.conn), 2)

    def test_empty_input(self):
        stats = ingest_stream(self.conn, [])

        self.assertEqual(stats.total, 0)
        self.assertEqual(stats.inserted, 0)
        self.assertEqual(count_alerts(self.conn), 0)

    def test_blank_lines(self):
        lines = [
            "\n",
            "   \n",
            self.make_line(),
            "\t\n",
        ]

        stats = ingest_stream(self.conn, lines)

        self.assertEqual(stats.total, 1)
        self.assertEqual(stats.inserted, 1)

    def test_successful_batch_committed(self):
        ingest_stream(
            self.conn, [self.make_line()]
        )

        self.assertFalse(self.conn.in_transaction)

        self.conn.rollback()

        self.assertEqual(count_alerts(self.conn), 1)

    def test_unexpected_failure_rolls_back(self):
        def failing_stream():
            yield self.make_line("a1")
            raise RuntimeError("Simulated stream failure")

        with self.assertRaises(RuntimeError):
            ingest_stream(self.conn, failing_stream())

        self.assertEqual(count_alerts(self.conn), 0)
        self.assertFalse(self.conn.in_transaction)

    def test_database_failure_rolls_back(self):
        with patch(
            "automation.ingest.insert_alert",
            side_effect=RuntimeError(
                "Simulated insertion failure"
            ),
        ):
            with self.assertRaises(RuntimeError):
                ingest_stream(
                    self.conn, [self.make_line()]
                )

        self.assertEqual(count_alerts(self.conn), 0)
        self.assertFalse(self.conn.in_transaction)

    def test_existing_transaction_rejected(self):
        self.conn.execute("BEGIN")

        try:
            with self.assertRaises(RuntimeError):
                ingest_stream(
                    self.conn, [self.make_line()]
                )

            self.assertTrue(self.conn.in_transaction)

        finally:
            self.conn.rollback()

    def test_classification_stored_correctly(self):
        raw = sample_alert()
        raw["rule"]["id"] = "5712"
        raw["rule"]["level"] = 10

        ingest_stream(
            self.conn, [json.dumps(raw)]
        )

        fingerprint = normalize_alert(raw).fingerprint

        stored = get_alert(self.conn, fingerprint)

        self.assertEqual(stored["priority"], "P2")
        self.assertEqual(stored["severity"], "high")
        self.assertEqual(
            stored["category"], "authentication"
        )
        self.assertEqual(stored["rule_level"], 10)

    def test_unknown_rule_accepted(self):
        raw = sample_alert()
        raw["rule"]["id"] = "99999"
        raw["rule"]["groups"] = []

        stats = ingest_stream(
            self.conn, [json.dumps(raw)]
        )

        fingerprint = normalize_alert(raw).fingerprint
        stored = get_alert(self.conn, fingerprint)

        self.assertEqual(stats.inserted, 1)
        self.assertEqual(
            stored["category"], "uncategorized"
        )

    def test_duplicate_preserves_investigation(self):
        raw = sample_alert()
        line = json.dumps(raw)

        ingest_stream(self.conn, [line])

        fingerprint = normalize_alert(raw).fingerprint

        self.conn.execute(
            "UPDATE alerts SET status = ? "
            "WHERE fingerprint = ?",
            ("investigating", fingerprint),
        )

        self.conn.commit()

        stats = ingest_stream(self.conn, [line])

        stored = get_alert(self.conn, fingerprint)

        self.assertEqual(stats.duplicates, 1)
        self.assertEqual(
            stored["status"], "investigating"
        )

    def test_previous_batch_survives_failure(self):
        ingest_stream(
            self.conn, [self.make_line("a1")]
        )

        def failing_stream():
            yield self.make_line("a2")
            raise RuntimeError("Simulated failure")

        with self.assertRaises(RuntimeError):
            ingest_stream(self.conn, failing_stream())

        self.assertEqual(count_alerts(self.conn), 1)

    def test_accounting_consistency(self):
        lines = [
            self.make_line("a1"),
            self.make_line("a2"),
            self.make_line("a1"),
            "invalid json",
        ]

        with redirect_stderr(io.StringIO()):
            stats = ingest_stream(self.conn, lines)

        self.assertEqual(
            stats.total,
            stats.inserted
            + stats.duplicates
            + stats.rejected,
        )


if __name__ == "__main__":
    unittest.main()
