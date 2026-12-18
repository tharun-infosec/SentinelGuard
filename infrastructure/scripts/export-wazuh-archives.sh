#!/usr/bin/env bash

set -euo pipefail

export PATH="/usr/sbin:/usr/bin:/sbin:/bin"
umask 077

readonly CONTAINER="single-node-wazuh.manager-1"
readonly EXPORT_DIR="/var/lib/sentinelguard/recovery"
readonly OUTPUT_FILE="${EXPORT_DIR}/wazuh-archives.jsonl"
readonly LOCK_FILE="${EXPORT_DIR}/.recovery.lock"
readonly START_DATE="2026-12-03"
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

if [[ "$EUID" -ne 0 || "$#" -ne 0 ]]; then
    echo "ERROR: Root execution without arguments required." >&2
    exit 1
fi

if [[ ! -d "$EXPORT_DIR" ]]; then
    echo "ERROR: Recovery directory is missing." >&2
    exit 1
fi

exec 9>"$LOCK_FILE"

if ! flock -n 9; then
    echo "ERROR: Another recovery export is running." >&2
    exit 1
fi

TEMP_FILE=$(mktemp "${EXPORT_DIR}/.recovery.XXXXXXXX")

echo "Starting historical Wazuh alert extraction."

EXTRACT_STATUS=0

(
    ulimit -f 51200 || exit 1

    /usr/bin/timeout --kill-after=5s 60s \
        /usr/bin/docker exec -i \
        --user wazuh \
        "$CONTAINER" \
        bash -s -- "$START_DATE" <<'CONTAINER_SCRIPT'
set -euo pipefail

start_date="$1"
today=$(date -u +%F)
root="/var/ossec/logs/alerts"

archive_list=$(find "$root" \
    -mindepth 3 \
    -maxdepth 3 \
    -type f \
    \( -name 'ossec-alerts-*.json' \
    -o -name 'ossec-alerts-*.json.gz' \))

if [[ -z "$archive_list" ]]; then
    exit 3
fi

eligible_count=0

while IFS= read -r path; do
    relative="${path#"$root"/}"

    if [[ ! "$relative" =~ ^([0-9]{4})/([A-Za-z]{3})/ossec-alerts-([0-9]{2})\.json(\.gz)?$ ]]; then
        continue
    fi

    year="${BASH_REMATCH[1]}"
    month="${BASH_REMATCH[2]}"
    day="${BASH_REMATCH[3]}"

    archive_date=$(LC_ALL=C date -u \
        -d "$day $month $year" +%F)

    if [[ "$archive_date" < "$start_date" ]]; then
        continue
    fi

    if [[ ! "$archive_date" < "$today" ]]; then
        continue
    fi

    if [[ "$path" -ef "$root/alerts.json" ]]; then
        continue
    fi
    eligible_count=$((eligible_count + 1))

    echo "Recovering archive: $archive_date" >&2

    case "$path" in
        *.json.gz)
            gzip -dc -- "$path"
            ;;
        *.json)
            cat -- "$path"
            ;;
    esac

done <<< "$archive_list"

if (( eligible_count == 0 )); then
    exit 3
fi

CONTAINER_SCRIPT
) > "$TEMP_FILE" || EXTRACT_STATUS=$?

if (( EXTRACT_STATUS == 3 )); then
    echo "No eligible historical archives. Previous export preserved."
    exit 3
fi

if (( EXTRACT_STATUS != 0 )); then
    echo "ERROR: Historical extraction failed." >&2
    exit 1
fi

FILE_SIZE=$(stat -c '%s' "$TEMP_FILE")

if (( FILE_SIZE > MAX_BYTES )); then
    echo "ERROR: Recovery export exceeds size limit." >&2
    exit 1
fi

/usr/bin/python3 -I - "$TEMP_FILE" "$START_DATE" <<'PY'
import json
import sys
from datetime import datetime, timezone

path = sys.argv[1]
start_date = sys.argv[2]
count = 0

try:
    with open(path, "rb") as stream:
        for number, line in enumerate(stream, 1):
            if not line.endswith(b"\n"):
                raise ValueError("Incomplete JSON record")

            if not line.strip():
                continue

            record = json.loads(line)

            if not isinstance(record, dict):
                raise ValueError("Invalid JSON record")

            timestamp = datetime.fromisoformat(
                record["timestamp"]
            )

            if timestamp.tzinfo is None:
                raise ValueError("Missing timezone")

            day = timestamp.astimezone(
                timezone.utc
            ).date().isoformat()

            if day < start_date:
                raise ValueError("Record outside recovery scope")

            count += 1

except (OSError, ValueError, KeyError, TypeError) as exc:
    print(
        f"ERROR: Recovery validation failed: "
        f"{type(exc).__name__}",
        file=sys.stderr,
    )
    sys.exit(1)

if count == 0:
    print(
        "ERROR: Eligible archives contain no valid records.",
        file=sys.stderr,
    )
    sys.exit(1)

print(f"Validated historical records: {count}")
PY

chown root:kali "$TEMP_FILE"
chmod 0640 "$TEMP_FILE"

mv -fT -- "$TEMP_FILE" "$OUTPUT_FILE"

TEMP_FILE=""

echo "Recovery export bytes: $FILE_SIZE"
echo "Historical Wazuh export: PASS"
