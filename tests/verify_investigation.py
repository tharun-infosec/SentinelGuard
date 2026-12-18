
"""Verify investigation transactions using an isolated database."""

import hashlib
import sqlite3

from contextlib import closing
from pathlib import Path

from automation.database import (
    DEFAULT_DB_PATH,
    connect_database,
)

from automation.investigation import (
    InvestigationError,
    InvestigationConflict,
    update_alert_status,
    get_investigation_history,
)


TEST_DB = Path(
    "data/investigation-tests/investigation.db"
).resolve(strict=True)


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert TEST_DB != DEFAULT_DB_PATH.resolve()

    production_before = checksum(DEFAULT_DB_PATH)

    with closing(connect_database(TEST_DB)) as conn:

        row = conn.execute(
            """
            SELECT fingerprint, alert_id, status
            FROM alerts
            WHERE rule_id = '5712'
            ORDER BY timestamp DESC
            LIMIT 1
            """
        ).fetchone()

        assert row is not None

        fingerprint = row["fingerprint"]

        assert row["status"] == "new"
        assert not get_investigation_history(
            conn, fingerprint
        )

        print("Selected alert:", row["alert_id"])
        print("Initial status: new")
        print()

        # Test 1: Successful investigation update.

        history_id = update_alert_status(
            conn,
            fingerprint,
            "new",
            "investigating",
            "lab-analyst",
            "Reviewing controlled SSH correlation alert.",
        )

        assert history_id > 0

        status = conn.execute(
            "SELECT status FROM alerts WHERE fingerprint = ?",
            (fingerprint,),
        ).fetchone()[0]

        assert status == "investigating"

        print("TEST 1 - Status update: PASS")

        # Test 2: Verify audit history.

        history = get_investigation_history(
            conn, fingerprint
        )

        assert len(history) == 1
        assert history[0]["previous_status"] == "new"
        assert history[0]["new_status"] == "investigating"
        assert history[0]["analyst"] == "lab-analyst"
        assert history[0]["notes"]
        assert history[0]["changed_at"]

        print("TEST 2 - Audit history: PASS")

        # Test 3: Reject stale status updates.

        try:
            update_alert_status(
                conn,
                fingerprint,
                "new",
                "resolved",
                "lab-analyst",
                "Stale update test.",
            )
        except InvestigationConflict:
            print("TEST 3 - Stale update rejected: PASS")
        else:
            raise AssertionError("Stale update accepted.")

        # Test 4: Reject invalid status.

        try:
            update_alert_status(
                conn,
                fingerprint,
                "investigating",
                "invalid_status",
                "lab-analyst",
                "Invalid status test.",
            )
        except InvestigationError:
            print("TEST 4 - Invalid status rejected: PASS")
        else:
            raise AssertionError("Invalid status accepted.")

        # Test 5: Reject empty notes.

        try:
            update_alert_status(
                conn,
                fingerprint,
                "investigating",
                "resolved",
                "lab-analyst",
                "   ",
            )
        except InvestigationError:
            print("TEST 5 - Empty notes rejected: PASS")
        else:
            raise AssertionError("Empty notes accepted.")

        # Test 6: Reject unchanged status.

        try:
            update_alert_status(
                conn,
                fingerprint,
                "investigating",
                "investigating",
                "lab-analyst",
                "Unchanged status test.",
            )
        except InvestigationError:
            print("TEST 6 - Unchanged status rejected: PASS")
        else:
            raise AssertionError("Unchanged status accepted.")

        # Test 7: Reject nonexistent alert.

        missing = "0" * 64

        assert conn.execute(
            "SELECT COUNT(*) FROM alerts WHERE fingerprint = ?",
            (missing,),
        ).fetchone()[0] == 0

        try:
            update_alert_status(
                conn,
                missing,
                "new",
                "investigating",
                "lab-analyst",
                "Missing alert test.",
            )
        except InvestigationError:
            print("TEST 7 - Missing alert rejected: PASS")
        else:
            raise AssertionError("Missing alert accepted.")

        # Test 8: Force audit insertion failure.

        conn.execute(
            """
            CREATE TEMP TRIGGER sg_test_audit_failure
            BEFORE INSERT ON investigation_history
            BEGIN
                SELECT RAISE(ABORT, 'Controlled test failure');
            END
            """
        )

        conn.commit()

        try:
            update_alert_status(
                conn,
                fingerprint,
                "investigating",
                "resolved",
                "lab-analyst",
                "Controlled rollback test.",
            )
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError("Expected audit failure.")

        finally:
            conn.execute(
                "DROP TRIGGER sg_test_audit_failure"
            )
            conn.commit()

        status = conn.execute(
            "SELECT status FROM alerts WHERE fingerprint = ?",
            (fingerprint,),
        ).fetchone()[0]

        assert status == "investigating"

        assert len(get_investigation_history(
            conn, fingerprint
        )) == 1

        print("TEST 8 - Atomic rollback: PASS")

        # Test 9: Successful investigation resolution.

        update_alert_status(
            conn,
            fingerprint,
            "investigating",
            "resolved",
            "lab-analyst",
            "Confirmed authorized laboratory simulation.",
        )

        print("TEST 9 - Investigation resolution: PASS")

    # Test 10: Verify persistence after reconnecting.

    with closing(connect_database(TEST_DB)) as conn:

        status = conn.execute(
            "SELECT status FROM alerts WHERE fingerprint = ?",
            (fingerprint,),
        ).fetchone()[0]

        history = get_investigation_history(
            conn, fingerprint
        )

        assert status == "resolved"
        assert len(history) == 2

        assert history[0]["previous_status"] == "investigating"
        assert history[0]["new_status"] == "resolved"
        assert history[1]["previous_status"] == "new"
        assert history[1]["new_status"] == "investigating"

        print("TEST 10 - Persistent audit history: PASS")

        assert conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0] == "ok"

        assert not conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        assert conn.execute(
            "SELECT COUNT(*) FROM alerts"
        ).fetchone()[0] == 353

        print()
        print("Final isolated alert status:", status)
        print("Investigation history records:", len(history))
        print("Total alerts preserved: 353")
        print("Database integrity: PASS")
        print("Foreign key integrity: PASS")

    assert production_before == checksum(DEFAULT_DB_PATH)

    print("Production database unchanged: PASS")
    print()
    print("Investigation transaction verification: PASS")


if __name__ == "__main__":
    main()
