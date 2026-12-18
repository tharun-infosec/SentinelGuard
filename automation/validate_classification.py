"""Validate SentinelGuard classification using real alerts."""

import json
import sys

from collections import Counter

from automation.normalizer import (
    NormalizationError,
    normalize_alert,
)

from automation.classifier import (
    POLICY_VERSION,
    classify_alert,
)


def main() -> int:
    total = 0
    successful = 0
    rejected = 0
    duplicates = 0
    downgrades = 0

    categories = Counter()
    priorities = Counter()
    event_types = Counter()
    fingerprints = set()
    high_priority = []

    for line_number, line in enumerate(sys.stdin, start=1):
        if not line.strip():
            continue

        total += 1

        try:
            raw = json.loads(line)
            normalized = normalize_alert(raw)
            classified = classify_alert(normalized)

        except (json.JSONDecodeError, NormalizationError) as exc:
            rejected += 1

            print(
                f"Rejected record at line {line_number}: "
                f"{type(exc).__name__}",
                file=sys.stderr,
            )

            continue

        successful += 1

        if normalized.fingerprint in fingerprints:
            duplicates += 1

        fingerprints.add(normalized.fingerprint)

        categories[classified.category] += 1
        priorities[classified.priority] += 1
        event_types[classified.event_type] += 1

        level = normalized.rule_level

        if level >= 12:
            expected = 1
        elif level >= 8:
            expected = 2
        elif level >= 5:
            expected = 3
        else:
            expected = 4

        actual = int(classified.priority[1:])

        if actual > expected:
            downgrades += 1

        if classified.priority in {"P1", "P2"}:
            high_priority.append(classified)

    print("\n=== SentinelGuard Classification Validation ===")
    print(f"Policy version: {POLICY_VERSION}")
    print(f"Total records: {total}")
    print(f"Successfully classified: {successful}")
    print(f"Rejected records: {rejected}")
    print(f"Duplicate fingerprints: {duplicates}")
    print(f"Priority downgrades: {downgrades}")
    print(f"Uncategorized alerts: {categories['uncategorized']}")

    print("\n=== Category Distribution ===")

    for category, count in categories.most_common():
        print(f"{category}: {count}")

    print("\n=== Priority Distribution ===")

    for priority in ("P1", "P2", "P3", "P4"):
        print(f"{priority}: {priorities[priority]}")

    print("\n=== Event Type Distribution ===")

    for event_type, count in event_types.most_common():
        print(f"{event_type}: {count}")

    print("\n=== High and Critical Priority Alerts ===")

    for record in high_priority:
        alert = record.alert

        print("-" * 60)
        print(f"Alert ID: {alert.alert_id}")
        print(f"Rule ID: {alert.rule_id}")
        print(f"Agent: {alert.agent_name}")
        print(f"Original level: {alert.rule_level}")
        print(f"Priority: {record.priority}")
        print(f"Category: {record.category}")
        print(f"Event type: {record.event_type}")
        print(f"Reason: {record.reason}")
        print(f"Recommendation: {record.recommendation}")

    if total == 0:
        print("\nValidation: FAIL - No records received")
        return 1

    rate = successful / total * 100

    print(f"\nClassification success rate: {rate:.2f}%")

    if (
        rejected
        or duplicates
        or downgrades
        or categories["uncategorized"]
    ):
        print("Validation: FAIL")
        return 1

    print("Validation: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
