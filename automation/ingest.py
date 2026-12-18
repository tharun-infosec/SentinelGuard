"""Batch ingestion of Wazuh JSON alerts into SentinelGuard."""

import argparse
import json
import os
import sqlite3
import sys

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from automation.normalizer import (
    NormalizationError,
    normalize_alert,
)

from automation.classifier import classify_alert

from automation.database import (
    DEFAULT_DB_PATH,
    connect_database,
    initialize_database,
    insert_alert,
    count_alerts,
    get_priority_counts,
    get_category_counts,
)


@dataclass
class IngestionStats:
    """Track results for one ingestion batch."""

    total: int = 0
    inserted: int = 0
    duplicates: int = 0
    rejected: int = 0


def ingest_stream(
    conn: sqlite3.Connection,
    lines: Iterable[str],
) -> IngestionStats:
    """Normalize, classify and store a batch of alerts."""

    stats = IngestionStats()

    if conn.in_transaction:
        raise RuntimeError(
            "Ingestion requires a clean transaction"
        )

    try:
        conn.execute("BEGIN IMMEDIATE")

        for line_number, line in enumerate(lines, start=1):
            if not line.strip():
                continue

            stats.total += 1

            try:
                raw = json.loads(line)
                normalized = normalize_alert(raw)
                classified = classify_alert(normalized)

            except (
                json.JSONDecodeError,
                NormalizationError,
            ) as exc:

                stats.rejected += 1

                print(
                    f"Rejected record at line {line_number}: "
                    f"{type(exc).__name__}",
                    file=sys.stderr,
                )

                continue

            if insert_alert(conn, classified):
                stats.inserted += 1
            else:
                stats.duplicates += 1

        conn.commit()

    except BaseException:
        conn.rollback()
        raise

    return stats


def print_summary(
    conn: sqlite3.Connection,
    stats: IngestionStats,
) -> None:
    """Display ingestion results and database statistics."""

    print("\n=== SentinelGuard Ingestion Summary ===")

    print(f"Records received: {stats.total}")
    print(f"New alerts inserted: {stats.inserted}")
    print(f"Duplicates skipped: {stats.duplicates}")
    print(f"Rejected records: {stats.rejected}")

    print("\n=== Persistent Database ===")
    print(f"Total stored alerts: {count_alerts(conn)}")

    print("\n=== Stored Priority Distribution ===")

    for priority, count in get_priority_counts(conn).items():
        print(f"{priority}: {count}")

    print("\n=== Stored Category Distribution ===")

    for category, count in get_category_counts(conn).items():
        print(f"{category}: {count}")


def main() -> int:
    """Command-line entry point."""

    parser = argparse.ArgumentParser(
        description="Ingest Wazuh JSON alerts into SentinelGuard"
    )

    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="SQLite database path",
    )

    args = parser.parse_args()

    # Restrict permissions for newly created runtime files.
    os.umask(0o077)

    conn = None

    try:
        conn = connect_database(args.db)

        initialize_database(conn)

        stats = ingest_stream(conn, sys.stdin)

        print_summary(conn, stats)

        if stats.total == 0:
            print("\nIngestion: FAIL - No records received")
            return 1

        if stats.rejected:
            print("\nIngestion: COMPLETED WITH REJECTIONS")
            return 2

        print("\nIngestion: PASS")
        return 0

    except (sqlite3.Error, OSError, RuntimeError) as exc:
        print(
            f"Ingestion failed: {type(exc).__name__}",
            file=sys.stderr,
        )
        return 1

    finally:
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    sys.exit(main())
