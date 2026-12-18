
"""Read-only database access for the SentinelGuard SOC dashboard."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_DB_PATH = (
    PROJECT_ROOT / "data" / "database" / "sentinelguard.db"
)

EXPECTED_SCHEMA_VERSION = 1


@contextmanager
def open_readonly_database(db_path=DEFAULT_DB_PATH):
    """Open an existing SQLite database in read-only mode."""

    path = Path(db_path).resolve(strict=True)

    if not path.is_file():
        raise ValueError("Database path is not a regular file.")

    uri = f"{path.as_uri()}?mode=ro"

    conn = sqlite3.connect(
        uri,
        uri=True,
        timeout=10,
    )

    try:
        conn.row_factory = sqlite3.Row

        conn.execute("PRAGMA query_only = ON")
        conn.execute("PRAGMA busy_timeout = 10000")

        version = conn.execute(
            "PRAGMA user_version"
        ).fetchone()[0]

        if version != EXPECTED_SCHEMA_VERSION:
            raise RuntimeError(
                f"Unsupported database schema version: {version}"
            )

        yield conn

    finally:
        conn.close()


def load_alerts(db_path=DEFAULT_DB_PATH):
    """Retrieve normalized and classified security alerts."""

    query = """
        SELECT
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
            policy_version,
            status,
            ingested_at
        FROM alerts
        ORDER BY timestamp DESC, fingerprint ASC
    """

    with open_readonly_database(db_path) as conn:
        alerts = pd.read_sql_query(query, conn)

    return alerts
