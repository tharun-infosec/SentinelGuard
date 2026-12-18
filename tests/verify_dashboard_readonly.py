
"""Verify dashboard database read-only protection."""

import hashlib
import sqlite3

from dashboard.data_access import (
    DEFAULT_DB_PATH,
    open_readonly_database,
)


def database_checksum():
    return hashlib.sha256(
        DEFAULT_DB_PATH.read_bytes()
    ).hexdigest()


def main():
    before = database_checksum()

    with open_readonly_database() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM alerts"
        ).fetchone()[0]

        print("Database read access: PASS")
        print("Total alerts:", count)

        query_only = conn.execute(
            "PRAGMA query_only"
        ).fetchone()[0]

        assert query_only == 1
        print("Query-only protection: PASS")

        # Attempt a harmless write operation.
        # WHERE 0 ensures no alert rows are changed.
        try:
            conn.execute(
                "UPDATE alerts SET status = status WHERE 0"
            )
        except sqlite3.OperationalError as exc:
            if "readonly" not in str(exc).lower():
                raise

            print("Write operation blocked: PASS")
        else:
            raise AssertionError(
                "Read-only protection failed."
            )

    after = database_checksum()

    assert before == after, "Database checksum changed."

    print("Database checksum unchanged: PASS")
    print()
    print("Dashboard read-only verification: PASS")


if __name__ == "__main__":
    main()
