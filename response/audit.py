"""Persistent audit records for SentinelGuard response operations."""

import sqlite3
import uuid
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_AUDIT_DB = (
    PROJECT_ROOT / "data" / "database" / "response.db"
)

SCHEMA_PATH = Path(__file__).with_name("audit_schema.sql")

FINAL_STATUSES = frozenset({
    "succeeded",
    "failed",
    "uncertain",
})


class ResponseAuditError(ValueError):
    """Raised when an audit operation is invalid."""


def connect_audit_database(path=DEFAULT_AUDIT_DB):
    """Open the response audit database."""

    conn = sqlite3.connect(str(path), timeout=10)

    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 10000")

    return conn


def initialize_audit_database(conn):
    """Initialize the response audit schema."""

    if conn.in_transaction:
        raise ResponseAuditError(
            "Unexpected active transaction"
        )

    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    try:
        conn.executescript(
            "BEGIN IMMEDIATE;\n" + schema + "\nCOMMIT;"
        )
    except BaseException:
        conn.rollback()
        raise


def validate_text(value, field, max_length):
    """Validate operator-supplied audit text."""

    if not isinstance(value, str):
        raise ResponseAuditError(f"Invalid {field}")

    value = value.strip()

    if not value or len(value) > max_length or "\x00" in value:
        raise ResponseAuditError(f"Invalid {field}")

    return value


def record_request(
    conn,
    target,
    operator,
    reason,
    approved=False,
    alert_id=None,
):
    """Persist an explicitly approved response request."""

    if approved is not True:
        raise ResponseAuditError("Explicit approval required")

    operator = validate_text(operator, "operator", 100)
    reason = validate_text(reason, "reason", 2000)

    if alert_id is not None:
        alert_id = validate_text(alert_id, "alert ID", 200)

    if conn.in_transaction:
        raise ResponseAuditError(
            "Unexpected active transaction"
        )

    request_id = uuid.uuid4().hex

    try:
        conn.execute("BEGIN IMMEDIATE")

        conn.execute(
            """
            INSERT INTO response_history (
                request_id,
                container_id,
                container_name,
                network_id,
                network_name,
                action,
                operator,
                reason,
                alert_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request_id,
                target["container_id"],
                target["container_name"],
                target["network_id"],
                target["network_name"],
                target["action"],
                operator,
                reason,
                alert_id,
            ),
        )

        conn.commit()

    except BaseException:
        conn.rollback()
        raise

    return request_id


def complete_request(conn, request_id, status, result):
    """Finalize a pending response request exactly once."""

    if status not in FINAL_STATUSES:
        raise ResponseAuditError("Invalid final status")

    result = validate_text(result, "result", 4000)

    if conn.in_transaction:
        raise ResponseAuditError(
            "Unexpected active transaction"
        )

    try:
        conn.execute("BEGIN IMMEDIATE")

        cursor = conn.execute(
            """
            UPDATE response_history
            SET status = ?,
                result = ?,
                completed_at = strftime(
                    '%Y-%m-%dT%H:%M:%fZ', 'now'
                )
            WHERE request_id = ?
              AND status = 'pending'
            """,
            (status, result, request_id),
        )

        if cursor.rowcount != 1:
            raise ResponseAuditError(
                "Request missing or already finalized"
            )

        conn.commit()

    except BaseException:
        conn.rollback()
        raise


def get_response_history(conn):
    """Return response records in reverse chronological order."""

    rows = conn.execute(
        """
        SELECT *
        FROM response_history
        ORDER BY id DESC
        """
    ).fetchall()

    return [dict(row) for row in rows]
