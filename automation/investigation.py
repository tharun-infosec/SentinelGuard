
"""Transactional alert investigation management."""

import re
import sqlite3

from pathlib import Path


VALID_STATUSES = (
    "new",
    "investigating",
    "resolved",
    "false_positive",
)

SCHEMA_PATH = Path(__file__).resolve().with_name(
    "investigation_schema.sql"
)


class InvestigationError(ValueError):
    """Invalid investigation operation."""


class InvestigationConflict(InvestigationError):
    """Alert status changed since it was retrieved."""


def initialize_investigation_schema(conn):
    """Create investigation history structures."""

    if conn.in_transaction:
        raise InvestigationError(
            "An existing transaction is active."
        )

    version = conn.execute(
        "PRAGMA user_version"
    ).fetchone()[0]

    if version != 1:
        raise InvestigationError(
            "Unsupported database schema version."
        )

    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    try:
        conn.executescript(
            "BEGIN IMMEDIATE;\n"
            + schema
            + "\nCOMMIT;"
        )

    except BaseException:
        conn.rollback()
        raise


def validate_text(value, field, max_length):
    """Validate required analyst input."""

    if not isinstance(value, str):
        raise InvestigationError(
            f"{field} must be text."
        )

    value = value.strip()

    if not value or len(value) > max_length:
        raise InvestigationError(
            f"{field} must contain 1-{max_length} characters."
        )

    if "\x00" in value:
        raise InvestigationError(
            f"{field} contains invalid characters."
        )

    return value


def update_alert_status(
    conn,
    fingerprint,
    expected_status,
    new_status,
    analyst,
    notes,
):
    """Update alert status and record audit history atomically."""

    if not isinstance(fingerprint, str) or not re.fullmatch(
        r"[0-9a-f]{64}", fingerprint
    ):
        raise InvestigationError("Invalid alert fingerprint.")

    if expected_status not in VALID_STATUSES:
        raise InvestigationError("Invalid expected status.")

    if new_status not in VALID_STATUSES:
        raise InvestigationError("Invalid new status.")

    if expected_status == new_status:
        raise InvestigationError(
            "The new status must be different."
        )

    analyst = validate_text(analyst, "Analyst", 100)
    notes = validate_text(notes, "Notes", 2000)

    if conn.in_transaction:
        raise InvestigationError(
            "An existing transaction is active."
        )

    if conn.execute(
        "PRAGMA foreign_keys"
    ).fetchone()[0] != 1:
        raise InvestigationError(
            "Foreign key enforcement is required."
        )

    try:
        conn.execute("BEGIN IMMEDIATE")

        row = conn.execute(
            """
            SELECT status
            FROM alerts
            WHERE fingerprint = ?
            """,
            (fingerprint,),
        ).fetchone()

        if row is None:
            raise InvestigationError("Alert not found.")

        current_status = row[0]

        if current_status != expected_status:
            raise InvestigationConflict(
                "Alert status has changed. Refresh and retry."
            )

        cursor = conn.execute(
            """
            UPDATE alerts
            SET status = ?
            WHERE fingerprint = ?
              AND status = ?
            """,
            (
                new_status,
                fingerprint,
                expected_status,
            ),
        )

        if cursor.rowcount != 1:
            raise InvestigationConflict(
                "Unable to update the expected alert."
            )

        cursor = conn.execute(
            """
            INSERT INTO investigation_history (
                fingerprint,
                previous_status,
                new_status,
                analyst,
                notes
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                fingerprint,
                current_status,
                new_status,
                analyst,
                notes,
            ),
        )

        history_id = cursor.lastrowid

        conn.commit()

        return history_id

    except BaseException:
        conn.rollback()
        raise


def get_investigation_history(conn, fingerprint):
    """Retrieve audit history for a selected alert."""

    cursor = conn.execute(
        """
        SELECT
            id,
            previous_status,
            new_status,
            analyst,
            notes,
            changed_at
        FROM investigation_history
        WHERE fingerprint = ?
        ORDER BY id DESC
        """,
        (fingerprint,),
    )

    columns = [
        item[0] for item in cursor.description
    ]

    return [
        dict(zip(columns, row))
        for row in cursor.fetchall()
    ]
