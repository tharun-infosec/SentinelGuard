#!/bin/bash

set -e

NGINX_PID=""

cleanup() {
    trap '' TERM INT
    set +e

    echo "[SentinelGuard] Graceful shutdown initiated..."

    if [ -n "$NGINX_PID" ]; then
        kill -QUIT "$NGINX_PID" 2>/dev/null
        wait "$NGINX_PID" 2>/dev/null
    fi

    echo "[SentinelGuard] Stopping Wazuh Agent..."
    /var/ossec/bin/wazuh-control stop

    echo "[SentinelGuard] Stopping SSH..."
    pkill -TERM -x sshd 2>/dev/null

    echo "[SentinelGuard] Stopping rsyslog..."
    pkill -TERM -x rsyslogd 2>/dev/null

    echo "[SentinelGuard] Waiting for background services..."

    for service in sshd rsyslogd; do
        for attempt in $(seq 1 10); do
            if ! pgrep -x "$service" >/dev/null; then
                break
            fi
            sleep 1
        done

        if pgrep -x "$service" >/dev/null; then
            echo "[SentinelGuard] WARNING: $service did not stop within timeout."
        else
            echo "[SentinelGuard] $service stopped successfully."
        fi
    done

    echo "[SentinelGuard] Shutdown complete."
}

trap 'exit 0' TERM INT
trap cleanup EXIT

echo "[SentinelGuard] Initializing endpoint..."

mkdir -p /run/sshd

echo "[SentinelGuard] Checking for existing services..."

for service in rsyslogd sshd nginx; do
    if pgrep -x "$service" >/dev/null; then
        echo "[SentinelGuard] Unexpected running service: $service"
        trap - EXIT
        exit 1
    fi
done

echo "[SentinelGuard] Removing stale runtime PID files..."

rm -f /run/rsyslogd.pid
rm -f /run/sshd.pid
rm -f /run/nginx.pid

echo "[SentinelGuard] Generating SSH host keys..."
ssh-keygen -A

echo "[SentinelGuard] Preparing authentication log..."
touch /var/log/auth.log
chown syslog:adm /var/log/auth.log
chmod 0640 /var/log/auth.log

echo "[SentinelGuard] Validating configurations..."
/usr/sbin/sshd -t
nginx -t
rsyslogd -N1

echo "[SentinelGuard] Starting rsyslog..."
rsyslogd

echo "[SentinelGuard] Starting SSH..."
/usr/sbin/sshd

echo "[SentinelGuard] Starting Wazuh Agent..."
/var/ossec/bin/wazuh-control start

echo "[SentinelGuard] Starting Nginx..."
nginx -g 'daemon off;' &
NGINX_PID=$!

wait "$NGINX_PID"
