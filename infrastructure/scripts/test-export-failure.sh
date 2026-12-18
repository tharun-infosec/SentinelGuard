#!/usr/bin/env bash

set -euo pipefail

SOURCE="/usr/local/libexec/sentinelguard/export-wazuh-alerts.sh"
TEST_DIR="/var/lib/sentinelguard/export-test"
TEST_SCRIPT="${TEST_DIR}/export-failure-test.sh"
TEST_OUTPUT="${TEST_DIR}/wazuh-current.jsonl"

if [[ "$EUID" -ne 0 ]]; then
    echo "ERROR: Root execution required." >&2
    exit 1
fi

umask 077

trap 'rm -f -- "$TEST_SCRIPT"' EXIT

BEFORE=$(sha256sum "$TEST_OUTPUT" | cut -d ' ' -f 1)
BEFORE_INODE=$(stat -c '%i' "$TEST_OUTPUT")

sed \
    -e 's|readonly CONTAINER="single-node-wazuh.manager-1"|readonly CONTAINER="sentinelguard-nonexistent-test-container"|' \
    -e 's|readonly EXPORT_DIR="/var/lib/sentinelguard/exports"|readonly EXPORT_DIR="/var/lib/sentinelguard/export-test"|' \
    "$SOURCE" > "$TEST_SCRIPT"

chmod 0700 "$TEST_SCRIPT"

grep -Fxq \
    'readonly CONTAINER="sentinelguard-nonexistent-test-container"' \
    "$TEST_SCRIPT"

grep -Fxq \
    'readonly EXPORT_DIR="/var/lib/sentinelguard/export-test"' \
    "$TEST_SCRIPT"

bash -n "$TEST_SCRIPT"

echo "=== Controlled Extraction Failure ==="

RESULT=0
"$TEST_SCRIPT" || RESULT=$?

echo "Exporter exit code: $RESULT"

if [[ "$RESULT" -ne 1 ]]; then
    echo "FAIL: Unexpected exporter exit code."
    exit 1
fi

AFTER=$(sha256sum "$TEST_OUTPUT" | cut -d ' ' -f 1)
AFTER_INODE=$(stat -c '%i' "$TEST_OUTPUT")

if [[ "$BEFORE" != "$AFTER" ]]; then
    echo "FAIL: Previous export content changed."
    exit 1
fi

if [[ "$BEFORE_INODE" != "$AFTER_INODE" ]]; then
    echo "FAIL: Previous export was replaced."
    exit 1
fi

if compgen -G "${TEST_DIR}/.wazuh-export.*" > /dev/null; then
    echo "FAIL: Temporary export files remain."
    exit 1
fi

echo "Previous export preserved: PASS"
echo "Published inode preserved: PASS"
echo "Temporary file cleanup: PASS"
echo "Controlled extraction failure test: PASS"
