"""Command-line interface for SentinelGuard reporting."""

import argparse
import os
import sqlite3
import sys

from reporting.data_access import (
    load_incident,
    ReportDataError,
)

from reporting.generator import build_report

from reporting.exporter import (
    export_report,
    ReportExportError,
)


def main():
    """Generate local incident reports."""

    os.umask(0o077)

    parser = argparse.ArgumentParser(
        description=(
            "SentinelGuard Incident Reporting Engine"
        )
    )

    parser.add_argument(
        "--fingerprint",
        required=True,
        help="Full 64-character alert fingerprint",
    )

    parser.add_argument(
        "--format",
        choices=("markdown", "html", "both"),
        default="both",
        help="Report output format (default: both)",
    )

    args = parser.parse_args()

    if os.geteuid() == 0:
        print(
            "ERROR: Run reporting as an unprivileged user.",
            file=sys.stderr,
        )
        return 1

    exported_paths = []

    try:
        incident = load_incident(args.fingerprint)

        report = build_report(incident)

        formats = (
            ("markdown", "html")
            if args.format == "both"
            else (args.format,)
        )

        print("=== SentinelGuard Incident Reporting ===")

        print("Alert ID:", report["alert_id"])
        print("Fingerprint:", report["fingerprint"])
        print("Priority:", incident["alert"]["priority"])
        print("Status:", incident["alert"]["status"])

        print(
            "Investigation records:",
            len(incident["investigations"]),
        )

        print(
            "Associated response records:",
            len(incident["responses"]),
        )

        for warning in incident["warnings"]:
            print("WARNING:", warning)

        print("\nGenerating reports...")

        for output_format in formats:

            path = export_report(
                report,
                output_format,
            )

            exported_paths.append(path)

            print(
                f"{output_format.upper()}: {path}"
            )

        print("\nReport generation: PASS")

        print(
            "Classification: Laboratory - Internal"
        )

        print(
            "Review reports before external sharing."
        )

        return 0

    except (
        ReportDataError,
        ReportExportError,
        sqlite3.Error,
        OSError,
        ValueError,
    ) as exc:

        print(
            f"ERROR: {exc}",
            file=sys.stderr,
        )

        if exported_paths:
            print(
                "Partial export completed. "
                "Previously generated files remain:",
                file=sys.stderr,
            )

            for path in exported_paths:
                print(path, file=sys.stderr)

        return 1

    except KeyboardInterrupt:

        print(
            "\nReport generation interrupted.",
            file=sys.stderr,
        )

        return 130


if __name__ == "__main__":
    raise SystemExit(main())
