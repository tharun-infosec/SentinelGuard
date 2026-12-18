#!/usr/bin/env bash

set -euo pipefail

export PATH="/usr/sbin:/usr/bin:/sbin:/bin"
umask 077

readonly CONTAINER="single-node-wazuh.manager-1"
readonly EXPORT_DIR="/var/lib/sentinelguard/exports"
readonly OUTPUT_FILE="${EXPORT_DIR}/wazuh-current.jsonl"
readonly LOCK_FILE="${EXPORT_DIR}/.export.lock"
readonly MAX_BYTES=52428800

TEMP_FILE=""

cleanup() {
    if [[ -n "$TEMP_FILE" ]]; then
        rm -f -- "$TEMP_FILE"
    fi
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

if [[ "$EUID" -ne 0 ]]; then
    echo "ERROR: Exporter requires root execution." >&2
    exit 1
fi

if [[ "$#" -ne 0 ]]; then
    echo "ERROR: Arguments are not accepted." >&2
    exit 1
fi

if [[ ! -d "$EXPORT_DIR" ]]; then
    echo "ERROR: Export directory is missing." >&2
    exit 1
fi

exec 9>"$LOCK_FILE"

if ! flock -n 9; then
    echo "Export skipped: another export is running."
    exit 3
fi

TEMP_FILE=$(mktemp "${EXPORT_DIR}/.wazuh-export.XXXXXXXX")

echo "Starting Wazuh alert extraction."

if ! (
    ulimit -f 51200 || exit 1

    /usr/bin/timeout --kill-after=5s 20s \
        /usr/bin/docker exec \
        --user wazuh \
        "$CONTAINER" \
        cat /var/ossec/logs/alerts/alerts.json
) > "$TEMP_FILE"; then
    echo "ERROR: Wazuh extraction failed." >&2
    exit 1
fi

FILE_SIZE=$(stat -c '%s' "$TEMP_FILE")

if (( FILE_SIZE > MAX_BYTES )); then
    echo "ERROR: Export exceeds size limit." >&2
    exit 1
fi

/usr/bin/python3 -I - "$TEMP_FILE" <<'PY'
import json
import sys

path = sys.argv[1]
count = 0

try:
    with open(path, "rb") as stream:
        for number, line in enumerate(stream, 1):
            if not line.endswith(b"\n"):
                raise ValueError(
                    f"Incomplete record at line {number}"
                )

            if not line.strip():
                continue

            record = json.loads(line)

            if not isinstance(record, dict):
                raise ValueError(
                    f"Invalid record at line {number}"
                )

            count += 1

except (OSError, ValueError) as exc:
    print(
        f"ERROR: Export validation failed: "
        f"{type(exc).__name__}",
        file=sys.stderr,
    )
    sys.exit(1)

if count == 0:
    print("No current alerts. Previous export preserved.")
    sys.exit(3)

print(f"Validated JSON records: {count}")
PY

chown root:kali "$TEMP_FILE"
chmod 0640 "$TEMP_FILE"

mv -fT -- "$TEMP_FILE" "$OUTPUT_FILE"

TEMP_FILE=""

echo "Export bytes: $FILE_SIZE"
echo "Wazuh alert export: PASS"
