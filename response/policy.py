"""Safety policy for SentinelGuard laboratory response operations."""

import re
import ipaddress

NETWORK_NAME = "sentinelguard-lab"
TARGET_NAME = "sentinelguard-response-client"
ROLE_LABEL = "sentinelguard.role"
ROLE_VALUE = "response-test-client"

PROTECTED_NAMES = frozenset({
    "sentinelguard-endpoint",
    "sentinelguard-collector",
    "sentinelguard-suricata",
    "single-node-wazuh.manager-1",
    "single-node-wazuh.indexer-1",
    "single-node-wazuh.dashboard-1",
})


class ResponsePolicyError(ValueError):
    """Raised when a response request violates safety policy."""


def validate_target(container, network, expected_id, action):
    """Validate an authorized laboratory containment target."""

    if action not in {"contain", "restore"}:
        raise ResponsePolicyError("Unsupported response action")

    if not re.fullmatch(r"[0-9a-f]{64}", expected_id):
        raise ResponsePolicyError("Full container ID required")

    if container.get("Id") != expected_id:
        raise ResponsePolicyError("Container identity mismatch")

    name = container.get("Name", "").lstrip("/")

    if name in PROTECTED_NAMES:
        raise ResponsePolicyError("Protected infrastructure target")

    if name != TARGET_NAME:
        raise ResponsePolicyError("Unauthorized container name")

    config = container.get("Config", {})
    labels = config.get("Labels") or {}

    if labels.get(ROLE_LABEL) != ROLE_VALUE:
        raise ResponsePolicyError("Required role label missing")

    if not container.get("State", {}).get("Running"):
        raise ResponsePolicyError("Target is not running")

    host = container.get("HostConfig", {})

    if host.get("Privileged") is not False:
        raise ResponsePolicyError("Privileged target rejected")

    if config.get("User") != "65534:65534":
        raise ResponsePolicyError("Unexpected container user")

    if host.get("ReadonlyRootfs") is not True:
        raise ResponsePolicyError("Writable root filesystem rejected")

    if "ALL" not in (host.get("CapDrop") or []):
        raise ResponsePolicyError("Required capability restrictions missing")

    if host.get("CapAdd"):
        raise ResponsePolicyError("Additional capabilities rejected")

    if container.get("Mounts") != []:
        raise ResponsePolicyError("Unexpected container mounts")

    if network.get("Name") != NETWORK_NAME:
        raise ResponsePolicyError("Unauthorized network")

    if network.get("Driver") != "bridge":
        raise ResponsePolicyError("Unexpected network driver")

    if network.get("Internal") is not True:
        raise ResponsePolicyError("Network is not internal")

    if network.get("EnableIPv6") is not False:
        raise ResponsePolicyError("Unexpected IPv6 configuration")

    memberships = container.get(
        "NetworkSettings", {}
    ).get("Networks")

    if not isinstance(memberships, dict):
        raise ResponsePolicyError("Invalid network membership data")

    if action == "contain":
        if set(memberships) != {NETWORK_NAME}:
            raise ResponsePolicyError("Unexpected network membership")

        member = memberships[NETWORK_NAME]

        if member.get("NetworkID") != network.get("Id"):
            raise ResponsePolicyError("Network identity mismatch")

        try:
            address = ipaddress.IPv4Address(member["IPAddress"])
            subnets = [
                ipaddress.IPv4Network(item["Subnet"])
                for item in network["IPAM"]["Config"]
            ]
        except (KeyError, TypeError, ValueError) as exc:
            raise ResponsePolicyError("Invalid IPv4 configuration") from exc

        if len(subnets) != 1 or address not in subnets[0]:
            raise ResponsePolicyError("Target outside laboratory subnet")

    elif memberships:
        raise ResponsePolicyError("Restore requires an isolated target")

    return {
        "container_id": expected_id,
        "container_name": name,
        "network_name": NETWORK_NAME,
        "network_id": network["Id"],
        "action": action,
    }
