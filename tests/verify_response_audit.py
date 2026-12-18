"""Isolated verification of response audit functionality."""

import json
import sqlite3
from pathlib import Path
from contextlib import closing

from response.policy import validate_target
from response.audit import (
    connect_audit_database,
    initialize_audit_database,
    record_request,
    complete_request,
    get_response_history,
    ResponseAuditError,
)


BASE = Path("data/response-tests")

with (BASE / "client.json").open() as file:
    client = json.load(file)[0]

with (BASE / "network.json").open() as file:
    network = json.load(file)[0]

target = validate_target(
    client, network, client["Id"], "contain"
)

passed = 0


def check(label, condition):
    global passed

    if not condition:
        raise AssertionError(f"{label}: FAIL")

    passed += 1
    print(f"{label}: PASS")


def expect_rejection(label, operation):
    global passed

    try:
        operation()
    except ResponseAuditError as exc:
        passed += 1
        print(f"{label}: PASS - {exc}")
    else:
        raise AssertionError(f"{label}: FAIL")


with closing(connect_audit_database(":memory:")) as conn:

    initialize_audit_database(conn)

    check(
        "Schema initialization",
        get_response_history(conn) == [],
    )

    expect_rejection(
        "Unapproved request rejection",
        lambda: record_request(
            conn, target, "lab-analyst",
            "Authorized simulation"
        ),
    )

    expect_rejection(
        "Empty operator rejection",
        lambda: record_request(
            conn, target, "", "Test",
            approved=True
        ),
    )

    expect_rejection(
        "Empty reason rejection",
        lambda: record_request(
            conn, target, "lab-analyst", " ",
            approved=True
        ),
    )

    check(
        "Rejected requests not recorded",
        get_response_history(conn) == [],
    )

    request_id = record_request(
        conn,
        target,
        "lab-analyst",
        "Simulated containment audit test",
        approved=True,
        alert_id="1796561292.6482",
    )

    history = get_response_history(conn)

    check(
        "Approved request recorded",
        len(history) == 1
        and history[0]["request_id"] == request_id,
    )

    check(
        "Initial pending status",
        history[0]["status"] == "pending"
        and history[0]["completed_at"] is None,
    )

    complete_request(
        conn, request_id, "succeeded",
        "Simulated successful containment"
    )

    history = get_response_history(conn)

    check(
        "Successful finalization",
        history[0]["status"] == "succeeded"
        and history[0]["completed_at"] is not None,
    )

    expect_rejection(
        "Duplicate finalization rejection",
        lambda: complete_request(
            conn, request_id, "failed",
            "Attempted overwrite"
        ),
    )

    expect_rejection(
        "Unknown request rejection",
        lambda: complete_request(
            conn, "nonexistent", "failed",
            "Unknown request"
        ),
    )

    expect_rejection(
        "Invalid final status rejection",
        lambda: complete_request(
            conn, request_id, "pending",
            "Invalid transition"
        ),
    )

    for status in ("failed", "uncertain"):

        new_id = record_request(
            conn, target, "lab-analyst",
            f"Simulated {status} outcome",
            approved=True,
        )

        complete_request(
            conn, new_id, status,
            f"Simulated result: {status}"
        )

        check(
            f"{status.capitalize()} outcome recording",
            get_response_history(conn)[0]["status"]
            == status,
        )

    check(
        "Original completed record preserved",
        get_response_history(conn)[-1]["status"]
        == "succeeded",
    )

    check(
        "Database integrity",
        conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0] == "ok",
    )

print(f"\nResponse audit verification: {passed}/15 PASS")
