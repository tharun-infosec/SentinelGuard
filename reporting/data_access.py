"""Read-only data retrieval for SentinelGuard reports."""

import json
import re
import sqlite3

from pathlib import Path
from contextlib import closing


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_ALERT_DB = (
    PROJECT_ROOT / "data" / "database" / "sentinelguard.db"
)

DEFAULT_RESPONSE_DB = (
    PROJECT_ROOT / "data" / "database" / "response.db"
)


class ReportDataError(RuntimeError):
    """Raised when report data cannot be retrieved safely."""


def connect_readonly(path):
    """Open an existing SQLite database in read-only mode."""

    path = Path(path).resolve(strict=True)

    if not path.is_file():
        raise ReportDataError("Database path is not a file")

    conn = sqlite3.connect(
        path.as_uri() + "?mode=ro",
        uri=True,
        timeout=10,
    )

    try:
        conn.row_factory = sqlite3.Row

        conn.execute("PRAGMA query_only = ON")
        conn.execute("PRAGMA busy_timeout = 10000")

        return conn

    except BaseException:
        conn.close()
        raise


def decode_list(value, field):
    """Decode and validate a stored JSON string list."""

    try:
        result = json.loads(value)

    except (TypeError, ValueError) as exc:
        raise ReportDataError(
            f"Invalid JSON in {field}"
        ) from exc

    if not isinstance(result, list):
        raise ReportDataError(
            f"Expected a list in {field}"
        )

    if not all(isinstance(item, str) for item in result):
        raise ReportDataError(
            f"Expected string values in {field}"
        )

    return result


def load_incident(
    fingerprint,
    alert_db=DEFAULT_ALERT_DB,
    response_db=DEFAULT_RESPONSE_DB,
):
    """Retrieve an alert and its associated audit history."""

    if not isinstance(fingerprint, str) or not re.fullmatch(
        r"[0-9a-f]{64}", fingerprint
    ):
        raise ReportDataError("Invalid alert fingerprint")

    with closing(connect_readonly(alert_db)) as conn:

        conn.execute("BEGIN")

        version = conn.execute(
            "PRAGMA user_version"
        ).fetchone()[0]

        if version != 1:
            raise ReportDataError(
                f"Unsupported alert schema version: {version}"
            )

        row = conn.execute(
            """
            SELECT *
            FROM alerts
            WHERE fingerprint = ?
            """,
            (fingerprint,),
        ).fetchone()

        if row is None:
            raise ReportDataError("Alert not found")

        alert = dict(row)

        alert["groups"] = decode_list(
            alert.pop("groups_json"),
            "groups_json",
        )

        alert["mitre_ids"] = decode_list(
            alert.pop("mitre_ids_json"),
            "mitre_ids_json",
        )

        investigations = [
            dict(item)
            for item in conn.execute(
                """
                SELECT *
                FROM investigation_history
                WHERE fingerprint = ?
                ORDER BY id ASC
                """,
                (fingerprint,),
            )
        ]

        matching_alerts = conn.execute(
            """
            SELECT COUNT(*)
            FROM alerts
            WHERE alert_id = ?
            """,
            (alert["alert_id"],),
        ).fetchone()[0]

    responses = []
    warnings = []

    if matching_alerts != 1:

        warnings.append(
            "Alert ID is ambiguous. Response records "
            "were not associated with this alert."
        )

    elif not Path(response_db).exists():

        warnings.append(
            "Response database unavailable. "
            "Response history could not be retrieved."
        )

    else:

        with closing(
            connect_readonly(response_db)
        ) as conn:

            responses = [
                dict(item)
                for item in conn.execute(
                    """
                    SELECT *
                    FROM response_history
                    WHERE alert_id = ?
                    ORDER BY id ASC
                    """,
                    (alert["alert_id"],),
                )
            ]

        if responses:
            warnings.append(
                "Response associations are based on "
                "manually supplied alert references "
                "and do not establish verified attribution."
            )

    return {
        "alert": alert,
        "investigations": investigations,
        "responses": responses,
        "warnings": warnings,
    }
