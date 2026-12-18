"""Repeatable tests for SentinelGuard investigation management."""

import sqlite3
import tempfile
import unittest

from pathlib import Path
from contextlib import closing

from automation.normalizer import normalize_alert
from automation.classifier import classify_alert

from automation.database import (
    connect_database,
    initialize_database,
    insert_alert,
    get_alert,
)

from automation.investigation import (
    InvestigationError,
    InvestigationConflict,
    initialize_investigation_schema,
    update_alert_status,
    get_investigation_history,
)

from test_normalizer import sample_alert


def make_alert(alert_id):
    raw = sample_alert()
    raw["id"] = alert_id
    return classify_alert(normalize_alert(raw))


class TestInvestigation(unittest.TestCase):

    def setUp(self):
        self.conn = connect_database(":memory:")
        self.addCleanup(self.conn.close)

        initialize_database(self.conn)
        initialize_investigation_schema(self.conn)

        self.alert = make_alert("investigation-001")
        self.fingerprint = self.alert.alert.fingerprint

        insert_alert(self.conn, self.alert)
        self.conn.commit()

    def status(self):
        return get_alert(
            self.conn, self.fingerprint
        )["status"]

    def history(self):
        return get_investigation_history(
            self.conn, self.fingerprint
        )

    def update(
        self,
        expected="new",
        new="investigating",
        analyst="lab-analyst",
        notes="Reviewing synthetic security alert.",
    ):
        return update_alert_status(
            self.conn,
            self.fingerprint,
            expected,
            new,
            analyst,
            notes,
        )

    def test_initial_status_and_history(self):
        self.assertEqual(self.status(), "new")
        self.assertEqual(self.history(), [])

    def test_successful_status_update(self):
        history_id = self.update()

        self.assertGreater(history_id, 0)
        self.assertEqual(
            self.status(), "investigating"
        )

    def test_audit_record_contents(self):
        self.update()

        history = self.history()

        self.assertEqual(len(history), 1)
        self.assertEqual(
            history[0]["previous_status"], "new"
        )
        self.assertEqual(
            history[0]["new_status"], "investigating"
        )
        self.assertEqual(
            history[0]["analyst"], "lab-analyst"
        )
        self.assertEqual(
            history[0]["notes"],
            "Reviewing synthetic security alert.",
        )
        self.assertTrue(history[0]["changed_at"])

    def test_stale_update_rejected(self):
        self.update()

        with self.assertRaises(InvestigationConflict):
            self.update(new="resolved")

        self.assertEqual(
            self.status(), "investigating"
        )
        self.assertEqual(len(self.history()), 1)

    def test_invalid_new_status(self):
        with self.assertRaises(InvestigationError):
            self.update(new="invalid")

        self.assertEqual(self.status(), "new")
        self.assertEqual(self.history(), [])

    def test_invalid_expected_status(self):
        with self.assertRaises(InvestigationError):
            self.update(expected="invalid")

    def test_unchanged_status_rejected(self):
        with self.assertRaises(InvestigationError):
            self.update(new="new")

        self.assertEqual(self.history(), [])

    def test_empty_analyst_rejected(self):
        with self.assertRaises(InvestigationError):
            self.update(analyst="   ")

    def test_empty_notes_rejected(self):
        with self.assertRaises(InvestigationError):
            self.update(notes="   ")

    def test_oversized_analyst_rejected(self):
        with self.assertRaises(InvestigationError):
            self.update(analyst="a" * 101)

    def test_oversized_notes_rejected(self):
        with self.assertRaises(InvestigationError):
            self.update(notes="a" * 2001)

    def test_null_character_rejected(self):
        with self.assertRaises(InvestigationError):
            self.update(notes="Invalid\x00notes")

    def test_invalid_fingerprint_rejected(self):
        with self.assertRaises(InvestigationError):
            update_alert_status(
                self.conn,
                "invalid-fingerprint",
                "new",
                "investigating",
                "lab-analyst",
                "Synthetic test.",
            )

    def test_missing_alert_rejected(self):
        missing = "0" * 64

        self.assertIsNone(
            get_alert(self.conn, missing)
        )

        with self.assertRaises(InvestigationError):
            update_alert_status(
                self.conn,
                missing,
                "new",
                "investigating",
                "lab-analyst",
                "Synthetic test.",
            )

    def test_atomic_rollback(self):
        self.conn.execute("""
            CREATE TEMP TRIGGER test_audit_failure
            BEFORE INSERT ON investigation_history
            BEGIN
                SELECT RAISE(
                    ABORT, 'Controlled test failure'
                );
            END
        """)

        self.conn.commit()

        with self.assertRaises(sqlite3.IntegrityError):
            self.update()

        self.assertEqual(self.status(), "new")
        self.assertEqual(self.history(), [])
        self.assertFalse(self.conn.in_transaction)

    def test_complete_investigation_lifecycle(self):
        self.update()

        self.update(
            expected="investigating",
            new="resolved",
        )

        self.assertEqual(self.status(), "resolved")

        history = self.history()

        self.assertEqual(len(history), 2)
        self.assertEqual(
            history[0]["new_status"], "resolved"
        )
        self.assertEqual(
            history[1]["new_status"], "investigating"
        )

    def test_history_isolation(self):
        second = make_alert("investigation-002")

        insert_alert(self.conn, second)
        self.conn.commit()

        self.update()

        self.assertEqual(len(self.history()), 1)

        self.assertEqual(
            get_investigation_history(
                self.conn, second.alert.fingerprint
            ),
            [],
        )

        self.assertEqual(
            get_alert(
                self.conn, second.alert.fingerprint
            )["status"],
            "new",
        )

    def test_duplicate_preserves_investigation(self):
        self.update()

        before = self.history()

        self.assertFalse(
            insert_alert(self.conn, self.alert)
        )

        self.conn.commit()

        self.assertEqual(
            self.status(), "investigating"
        )
        self.assertEqual(self.history(), before)

    def test_repeated_schema_initialization(self):
        self.update()

        before = self.history()

        initialize_investigation_schema(self.conn)

        self.assertEqual(
            self.status(), "investigating"
        )
        self.assertEqual(self.history(), before)

    def test_database_integrity(self):
        self.update()

        self.assertEqual(
            self.conn.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0],
            "ok",
        )

        self.assertEqual(
            self.conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall(),
            [],
        )

    def test_persistence_across_connections(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.db"

            with closing(connect_database(path)) as conn:
                initialize_database(conn)
                initialize_investigation_schema(conn)

                insert_alert(conn, self.alert)
                conn.commit()

                update_alert_status(
                    conn,
                    self.fingerprint,
                    "new",
                    "investigating",
                    "lab-analyst",
                    "Persistence test.",
                )

            with closing(connect_database(path)) as conn:
                stored = get_alert(
                    conn, self.fingerprint
                )

                history = get_investigation_history(
                    conn, self.fingerprint
                )

                self.assertEqual(
                    stored["status"], "investigating"
                )
                self.assertEqual(len(history), 1)
                self.assertEqual(
                    history[0]["notes"],
                    "Persistence test.",
                )


if __name__ == "__main__":
    unittest.main()
