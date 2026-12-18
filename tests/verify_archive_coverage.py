import json
import sys
from pathlib import Path

from automation.database import connect_database
from automation.normalizer import normalize_alert


def main():
    if len(sys.argv) != 2:
        print("Usage: verify_archive_coverage.py <jsonl-file>")
        return 1

    archive = Path(sys.argv[1])

    fingerprints = set()
    total = 0
    duplicates = 0
    missing = 0

    conn = connect_database()

    try:
        conn.execute("PRAGMA query_only = ON")

        with archive.open("r", encoding="utf-8") as stream:
            for line in stream:
                if not line.strip():
                    continue

                total += 1

                record = json.loads(line)
                alert = normalize_alert(record)

                if alert.fingerprint in fingerprints:
                    duplicates += 1
                    continue

                fingerprints.add(alert.fingerprint)

                stored = conn.execute(
                    "SELECT fingerprint FROM alerts "
                    "WHERE fingerprint = ?",
                    (alert.fingerprint,),
                ).fetchone()

                if stored is None:
                    missing += 1

        matched = len(fingerprints) - missing

        coverage = (
            matched / len(fingerprints) * 100
            if fingerprints else 0
        )

        print("=== SentinelGuard Archive Coverage ===")
        print("Archive:", archive.name)
        print("Total records:", total)
        print("Unique fingerprints:", len(fingerprints))
        print("Duplicate records:", duplicates)
        print("Matched database alerts:", matched)
        print("Missing database alerts:", missing)
        print(f"Coverage: {coverage:.2f}%")

        if fingerprints and missing == 0:
            print("Archive coverage: PASS")
            return 0

        print("Archive coverage: FAIL")
        return 1

    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
