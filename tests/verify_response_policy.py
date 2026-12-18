"""Validate response policy against live inspection snapshots."""

import json
from pathlib import Path

from response.policy import validate_target, ResponsePolicyError


BASE = Path("data/response-tests")


def load_snapshot(name):
    with (BASE / name).open() as file:
        return json.load(file)[0]


client = load_snapshot("client.json")
network = load_snapshot("network.json")
endpoint = load_snapshot("endpoint.json")

result = validate_target(
    client,
    network,
    client["Id"],
    "contain",
)

print("Authorized target: PASS")
print(json.dumps(result, indent=2))


def expect_rejection(label, target, expected_id, action):
    try:
        validate_target(
            target,
            network,
            expected_id,
            action,
        )
    except ResponsePolicyError as exc:
        print(f"{label}: PASS - {exc}")
    else:
        raise AssertionError(f"{label}: FAIL")


expect_rejection(
    "Protected endpoint rejection",
    endpoint,
    endpoint["Id"],
    "contain",
)

expect_rejection(
    "Incorrect identity rejection",
    client,
    "0" * 64,
    "contain",
)

expect_rejection(
    "Unsupported action rejection",
    client,
    client["Id"],
    "delete",
)

expect_rejection(
    "Invalid restore state rejection",
    client,
    client["Id"],
    "restore",
)

print("\nAll five policy verification checks: PASS")
