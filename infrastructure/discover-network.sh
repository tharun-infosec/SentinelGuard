#!/usr/bin/env bash

set -euo pipefail

NETWORK_NAME="sentinelguard-lab"

NETWORK_JSON=$(docker network inspect "$NETWORK_NAME")

NETWORK_DETAILS=$(printf '%s\n' "$NETWORK_JSON" | python3 -c '
import sys
import json
import ipaddress

network = json.load(sys.stdin)[0]

if network["Driver"] != "bridge":
    sys.exit("ERROR: Expected a bridge network.")

if not network["Internal"]:
    sys.exit("ERROR: Expected an internal network.")

bridge = network.get("Options", {}).get(
    "com.docker.network.bridge.name"
) or "br-" + network["Id"][:12]

subnets = [
    config["Subnet"]
    for config in network["IPAM"]["Config"]
    if "Subnet" in config
    and ipaddress.ip_network(config["Subnet"]).version == 4
]

if len(subnets) != 1:
    sys.exit("ERROR: Expected exactly one IPv4 subnet.")

print(bridge, subnets[0])
')

read -r BRIDGE_NAME LAB_SUBNET <<< "$NETWORK_DETAILS"

if ! ip link show "$BRIDGE_NAME" >/dev/null 2>&1; then
    echo "ERROR: Bridge interface does not exist." >&2
    exit 1
fi

echo "Network: $NETWORK_NAME"
echo "Driver: bridge"
echo "Internal: true"
echo "Bridge: $BRIDGE_NAME"
echo "Subnet: $LAB_SUBNET"
echo "Network validation: PASS"
