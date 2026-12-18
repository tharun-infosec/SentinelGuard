import sqlite3
import subprocess
import sys
import time
from pathlib import Path


def main():
    if len(sys.argv) != 2:
        print("Usage: verify_database_lock.py TEST_DATABASE")
        return 1

    project_root = Path(__file__).resolve().parents[1]
    test_root = project_root / "data" / "recovery-tests"
    db_path = Path(sys.argv[1]).resolve()

    if not db_path.is_relative_to(test_root.resolve()):
        print("ERROR: Only isolated test databases are allowed.")
        return 1

    if not db_path.is_file():
        print("ERROR: Test database does not exist.")
        return 1

    export_path = Path(
        "/var/lib/sentinelguard/exports/wazuh-current.jsonl"
    )

    conn = sqlite3.connect(db_path, timeout=10)
    process = None

    try:
        before = conn.execute(
            "SELECT COUNT(*) FROM alerts"
        ).fetchone()[0]

        conn.execute("BEGIN IMMEDIATE")

        print("Database write lock acquired.", flush=True)

        with export_path.open("rb") as source:
            started = time.monotonic()

            process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "automation.ingest",
                    "--db",
                    str(db_path),
                ],
                stdin=source,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=project_root,
            )

            print(
                f"Ingestion process started: {process.pid}",
                flush=True,
            )

            time.sleep(5)

            waiting = process.poll() is None

            print(f"Process still running: {waiting}")

            conn.commit()

            print("Database write lock released.", flush=True)

            stdout, stderr = process.communicate(timeout=20)
            elapsed = time.monotonic() - started

        print(stdout)

        if stderr:
            print(stderr)

        after = conn.execute(
            "SELECT COUNT(*) FROM alerts"
        ).fetchone()[0]

        integrity = conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        print(f"Ingestion exit code: {process.returncode}")
        print(f"Elapsed seconds: {elapsed:.3f}")
        print(f"Alerts before: {before}")
        print(f"Alerts after: {after}")
        print(f"Database integrity: {integrity}")

        passed = (
            waiting
            and process.returncode == 0
            and elapsed >= 5
            and before == after
            and integrity == "ok"
        )

        print(
            "Controlled lock test: "
            + ("PASS" if passed else "FAIL")
        )

        return 0 if passed else 1

    finally:
        if conn.in_transaction:
            conn.rollback()

        if process is not None and process.poll() is None:
            process.kill()
            process.communicate()

        conn.close()


if __name__ == "__main__":
    sys.exit(main())
