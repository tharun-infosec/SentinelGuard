"""Isolated verification of response service safeguards."""

import sqlite3

from contextlib import closing
from unittest.mock import patch

from response.audit import (
    initialize_audit_database,
    record_request,
    complete_request,
    get_response_history,
)

from response.service import (
    process_response,
    ResponseServiceError,
)


TARGET = {
    "container_id": "a" * 64,
    "container_name": "sentinelguard-response-client",
    "network_id": "b" * 64,
    "network_name": "sentinelguard-lab",
    "action": "contain",
}


def expect_rejection(conn, approved):

    with patch(
        "response.service.prepare_action"
    ) as prepare, patch(
        "response.service.execute_action"
    ) as execute:

        try:
            process_response(
                conn,
                TARGET,
                "test-analyst",
                "Isolated safeguard verification",
                approved=approved,
            )

        except ResponseServiceError as exc:
            prepare.assert_not_called()
            execute.assert_not_called()
            return str(exc)

        raise AssertionError(
            "Unsafe response request was accepted"
        )


def main():

    with closing(sqlite3.connect(":memory:")) as conn:

        conn.row_factory = sqlite3.Row

        initialize_audit_database(conn)

        message = expect_rejection(conn, False)

        assert len(get_response_history(conn)) == 0

        print("Unapproved execution rejection: PASS")
        print("Reason:", message)

        request_id = record_request(
            conn,
            TARGET,
            "test-analyst",
            "Simulated interrupted response",
            approved=True,
        )

        message = expect_rejection(conn, True)

        assert len(get_response_history(conn)) == 1

        print("Pending request execution block: PASS")
        print("Reason:", message)

        complete_request(
            conn,
            request_id,
            "uncertain",
            "Simulated verification failure",
        )

        message = expect_rejection(conn, True)

        history = get_response_history(conn)

        assert len(history) == 1
        assert history[0]["status"] == "uncertain"

        print("Uncertain request execution block: PASS")
        print("Reason:", message)

        assert conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0] == "ok"

        print("Audit integrity preservation: PASS")

    print("\nResponse service verification: 4/4 PASS")


if __name__ == "__main__":
    main()
