"""Persistent SQLite storage for SentinelGuard alerts."""

import json
import sqlite3

from pathlib import Path

from automation.classifier import ClassifiedAlert


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_DB_PATH = (
    PROJECT_ROOT / "data" / "database" / "sentinelguard.db"
)

SCHEMA_PATH = Path(__file__).resolve().with_name("schema.sql")

SCHEMA_VERSION = 1


INSERT_ALERT_SQL = """
INSERT INTO alerts (
    fingerprint,
    alert_id,
    timestamp,
    manager_name,
    rule_id,
    rule_level,
    description,
    agent_id,
    agent_name,
    source_ip,
    destination_ip,
    decoder,
    location,
    groups_json,
    mitre_ids_json,
    signature_id,
    category,
    event_type,
    priority,
    severity,
    reason,
    recommendation,
    policy_version
)
VALUES (
    :fingerprint,
    :alert_id,
    :timestamp,
    :manager_name,
    :rule_id,
    :rule_level,
    :description,
    :agent_id,
    :agent_name,
    :source_ip,
    :destination_ip,
    :decoder,
    :location,
    :groups_json,
    :mitre_ids_json,
    :signature_id,
    :category,
    :event_type,
    :priority,
    :severity,
    :reason,
    :recommendation,
    :policy_version
)
ON CONFLICT(fingerprint) DO NOTHING
"""


def connect_database(
    db_path: str | Path = DEFAULT_DB_PATH,
) -> sqlite3.Connection:
    """Open a configured SQLite database connection."""

    conn = sqlite3.connect(
        str(db_path),
        timeout=10.0,
    )

    try:
        conn.row_factory = sqlite3.Row

        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 10000")

        return conn

    except Exception:
        conn.close()
        raise


def initialize_database(
    conn: sqlite3.Connection,
) -> None:
    """Initialize the database schema and version."""

    version = conn.execute(
        "PRAGMA user_version"
    ).fetchone()[0]

    if version not in (0, SCHEMA_VERSION):
        raise RuntimeError(
            f"Unsupported database schema version: {version}"
        )

    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    try:
        conn.executescript(
            "BEGIN IMMEDIATE;\n"
            + schema
            + f"\nPRAGMA user_version = {SCHEMA_VERSION};\n"
            + "COMMIT;"
        )

    except sqlite3.Error:
        conn.rollback()
        raise


def insert_alert(
    conn: sqlite3.Connection,
    classified: ClassifiedAlert,
) -> bool:
    """Insert an alert, returning False for duplicates."""

    record = classified.to_dict()

    record["groups_json"] = json.dumps(
        record.pop("groups"),
        ensure_ascii=False,
    )

    record["mitre_ids_json"] = json.dumps(
        record.pop("mitre_ids"),
        ensure_ascii=False,
    )

    cursor = conn.execute(
        INSERT_ALERT_SQL,
        record,
    )

    return cursor.rowcount == 1


def count_alerts(conn: sqlite3.Connection) -> int:
    """Return the total number of stored alerts."""

    return conn.execute(
        "SELECT COUNT(*) FROM alerts"
    ).fetchone()[0]


def get_alert(
    conn: sqlite3.Connection,
    fingerprint: str,
) -> dict | None:
    """Retrieve an alert by its unique fingerprint."""

    row = conn.execute(
        """
        SELECT *
        FROM alerts
        WHERE fingerprint = ?
        """,
        (fingerprint,),
    ).fetchone()

    return dict(row) if row is not None else None


def get_priority_counts(
    conn: sqlite3.Connection,
) -> dict[str, int]:
    """Return alert counts for each priority."""

    counts = {
        "P1": 0,
        "P2": 0,
        "P3": 0,
        "P4": 0,
    }

    rows = conn.execute(
        """
        SELECT priority, COUNT(*) AS total
        FROM alerts
        GROUP BY priority
        """
    )

    for row in rows:
        counts[row["priority"]] = row["total"]

    return counts


def get_category_counts(
    conn: sqlite3.Connection,
) -> dict[str, int]:
    """Return alert counts grouped by category."""

    rows = conn.execute(
        """
        SELECT category, COUNT(*) AS total
        FROM alerts
        GROUP BY category
        ORDER BY total DESC, category ASC
        """
    )

    return {
        row["category"]: row["total"]
        for row in rows
    }
