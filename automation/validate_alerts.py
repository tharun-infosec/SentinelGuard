"""Validate real Wazuh alerts using the SentinelGuard normalizer."""

import json
import sys

from collections import Counter

from automation.normalizer import (
    NormalizationError,
    normalize_alert,
)


def main() -> int:
    total = 0
    successful = 0
    failed = 0
    duplicates = 0

    fingerprints = set()
    rule_counts = Counter()
    level_counts = Counter()
    source_ip_count = 0
    destination_ip_count = 0
    mitre_count = 0

    for line_number, line in enumerate(sys.stdin, start=1):
        if not line.strip():
            continue

        total += 1

        try:
            raw = json.loads(line)
            alert = normalize_alert(raw)

        except (json.JSONDecodeError, NormalizationError) as exc:
            failed += 1
            print(
                f"Rejected record at line {line_number}: "
                f"{type(exc).__name__}",
                file=sys.stderr,
            )
            continue

        successful += 1

        if alert.fingerprint in fingerprints:
            duplicates += 1

        fingerprints.add(alert.fingerprint)

        rule_counts[alert.rule_id] += 1
        level_counts[alert.rule_level] += 1

        if alert.source_ip is not None:
            source_ip_count += 1

        if alert.destination_ip is not None:
            destination_ip_count += 1

        if alert.mitre_ids:
            mitre_count += 1

    print("\n=== SentinelGuard Alert Validation ===")
    print(f"Total records: {total}")
    print(f"Successfully normalized: {successful}")
    print(f"Rejected records: {failed}")
    print(f"Duplicate fingerprints: {duplicates}")
    print(f"Unique fingerprints: {len(fingerprints)}")

    print("\n=== Field Availability ===")
    print(f"Alerts with source IP: {source_ip_count}")
    print(f"Alerts with destination IP: {destination_ip_count}")
    print(f"Alerts with MITRE IDs: {mitre_count}")

    print("\n=== Detection Rules ===")
    for rule_id, count in sorted(rule_counts.items()):
        print(f"Rule {rule_id}: {count}")

    print("\n=== Original Wazuh Severity ===")
    for level, count in sorted(level_counts.items()):
        print(f"Level {level}: {count}")

    if total == 0:
        print("\nValidation: FAIL - No records received")
        return 1

    rate = successful / total * 100
    print(f"\nNormalization success rate: {rate:.2f}%")

    if failed:
        print("Validation: FAIL")
        return 1

    print("Validation: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
