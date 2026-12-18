"""Operator-controlled SentinelGuard incident response CLI."""

import argparse
import json
import os
import sys

from contextlib import closing

from response.audit import (
    connect_audit_database,
    initialize_audit_database,
    get_response_history,
    DEFAULT_AUDIT_DB,
)

from response.executor import prepare_action
from response.locking import response_lock
from response.service import process_response


def build_parser():
    parser = argparse.ArgumentParser(
        description="SentinelGuard controlled lab response"
    )

    parser.add_argument(
        "action",
        choices=["contain", "restore", "history"],
    )

    parser.add_argument("--container-id")
    parser.add_argument("--operator")
    parser.add_argument("--reason")
    parser.add_argument("--alert-id")

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Request actual execution with confirmation",
    )

    return parser


def main():
    os.umask(0o077)

    parser = build_parser()
    args = parser.parse_args()

    if os.geteuid() == 0:
        print(
            "Do not run this Python CLI as root.",
            file=sys.stderr,
        )
        return 1

    try:
        if args.action == "history":

            if not DEFAULT_AUDIT_DB.exists():
                print("No response audit database exists.")
                return 0

            with response_lock():
                with closing(
                    connect_audit_database()
                ) as conn:

                    history = get_response_history(conn)

                    print(json.dumps(history, indent=2))

            return 0

        if not args.container_id:
            parser.error("--container-id is required")

        if args.execute:
            if not args.operator or not args.reason:
                parser.error(
                    "--operator and --reason are required"
                )

        with response_lock():

            target = prepare_action(
                args.container_id,
                args.action,
            )

            print("\nValidated response target:")
            print(json.dumps(target, indent=2))

            if not args.execute:
                print("\nDRY RUN: No action executed.")
                return 0

            print("\nOperator:", args.operator)
            print("Reason:", args.reason)
            print("Alert ID:", args.alert_id or "Not supplied")

            confirmation = (
                f"{args.action.upper()} "
                f"{target['container_id']}"
            )

            print("\nTo authorize this action, enter:")
            print(confirmation)

            answer = input("\nConfirmation: ").strip()

            if answer != confirmation:
                print("Approval rejected. No action executed.")
                return 1

            with closing(
                connect_audit_database()
            ) as conn:

                initialize_audit_database(conn)

                result = process_response(
                    conn,
                    target,
                    args.operator,
                    args.reason,
                    approved=True,
                    alert_id=args.alert_id,
                )

            print("\nResponse outcome:")
            print(json.dumps(result, indent=2))

            return (
                0 if result["status"] == "succeeded"
                else 2
            )

    except (KeyboardInterrupt, EOFError):
        print(
            "\nInterrupted. Inspect target state and audit "
            "history before attempting another response.",
            file=sys.stderr,
        )
        return 130

    except Exception as exc:
        print(f"Response error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
