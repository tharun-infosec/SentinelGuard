#!/usr/bin/env bash

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

TEMPLATE="$PROJECT_ROOT/detection/suricata/config/suricata.yaml.template"
OUTPUT_DIR="$PROJECT_ROOT/data/generated"
OUTPUT="$OUTPUT_DIR/suricata.yaml"

NETWORK_DETAILS=$(bash "$PROJECT_ROOT/infrastructure/discover-network.sh")

printf '%s\n' "$NETWORK_DETAILS"

BRIDGE_NAME=$(printf '%s\n' "$NETWORK_DETAILS" | awk '/^Bridge: / {print $2}')
LAB_SUBNET=$(printf '%s\n' "$NETWORK_DETAILS" | awk '/^Subnet: / {print $2}')

if [[ -z "$BRIDGE_NAME" || -z "$LAB_SUBNET" ]]; then
    echo "ERROR: Network discovery returned incomplete values." >&2
    exit 1
fi

mkdir -p "$OUTPUT_DIR"

python3 - "$TEMPLATE" "$OUTPUT" "$BRIDGE_NAME" "$LAB_SUBNET" <<'PYTHON'
import sys
import ipaddress
from pathlib import Path

template = Path(sys.argv[1])
output = Path(sys.argv[2])
bridge = sys.argv[3]
subnet = sys.argv[4]

ipaddress.IPv4Network(subnet)

content = template.read_text()

replacements = {
    "__LAB_BRIDGE__": bridge,
    "__LAB_SUBNET__": subnet,
}

for placeholder, value in replacements.items():
    if content.count(placeholder) != 1:
        sys.exit(f"ERROR: Expected exactly one {placeholder}")

    content = content.replace(placeholder, value)

temporary = output.with_suffix(".tmp")
temporary.write_text(content)
temporary.replace(output)

print(f"Generated configuration: {output}")
print("Configuration generation: PASS")
PYTHON
