"""Verify the live SentinelGuard automation test alert."""

from automation.database import (
    connect_database,
    count_alerts,
)


EXPECTED_ALERT_ID = "1796390306.14242"

EXPECTED_FIELDS = {
    "manager_name": "wazuh.manager",
    "rule_id": "86601",
    "rule_level": 3,
    "agent_id": "003",
    "agent_name": "sentinelguard-collector",
    "source_ip": "172.19.0.5",
    "destination_ip": "172.19.0.3",
    "signature_id": "1000001",
    "category": "network_detection",
    "event_type": "lab_test_marker",
    "priority": "P4",
    "severity": "low",
    "status": "new",
    "policy_version": "1.0.0",
}


def main():
    conn = connect_database()

    try:
        rows = conn.execute(
            """
            SELECT *
            FROM alerts
            WHERE alert_id = ?
            AND manager_name = ?
            """,
            (EXPECTED_ALERT_ID, "wazuh.manager"),
        ).fetchall()

        print("=== Live Alert Verification ===")
        print("Matching records:", len(rows))

        if len(rows) != 1:
            print("Verification: FAIL")
            return 1

        row = rows[0]
        failures = 0

        print("\n=== Field Validation ===")

        for field, expected in EXPECTED_FIELDS.items():
            actual = row[field]
            passed = actual == expected

            if not passed:
                failures += 1

            result = "PASS" if passed else "FAIL"

            print(f"{field}: {actual} [{result}]")

            if not passed:
                print(f"  Expected: {expected}")

        print("\n=== Alert Metadata ===")
        print("Alert ID:", row["alert_id"])
        print("Timestamp:", row["timestamp"])
        print("Ingested at:", row["ingested_at"])
        print("Fingerprint:", row["fingerprint"])
        print("Recommendation:", row["recommendation"])

        print("\n=== Database Verification ===")

        total = count_alerts(conn)

        unique = conn.execute(
            "SELECT COUNT(DISTINCT fingerprint) "
            "FROM alerts"
        ).fetchone()[0]

        integrity = conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        print("Total alerts:", total)
        print("Unique fingerprints:", unique)
        print("Integrity:", integrity)

        passed = (
            failures == 0
            and total >= 341
            and total == unique
            and integrity == "ok"
        )

        print("\nField validation failures:", failures)

        print(
            "Live ingestion verification:",
            "PASS" if passed else "FAIL",
        )

        return 0 if passed else 1

    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
