#!/bin/bash

set -e

echo "[SentinelGuard] Checking Suricata log access..."

if [ ! -r /var/log/suricata/eve.json ]; then
    echo "[ERROR] Suricata EVE JSON file is not readable."
    exit 1
fi

cleanup() {
    echo "[SentinelGuard] Stopping Wazuh collector..."
    /var/ossec/bin/wazuh-control stop
    exit 0
}

trap cleanup SIGTERM SIGINT

echo "[SentinelGuard] Starting Wazuh collector..."
/var/ossec/bin/wazuh-control start

echo "[SentinelGuard] Monitoring collector logs..."
tail -n 30 -F /var/ossec/logs/ossec.log &

wait $!
