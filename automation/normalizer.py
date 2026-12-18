"""Normalize Wazuh alerts into a consistent SentinelGuard schema."""

import hashlib
import ipaddress
import json

from dataclasses import dataclass, asdict
from datetime import datetime, timezone


class NormalizationError(ValueError):
    """Raised when an alert cannot be normalized safely."""


@dataclass(frozen=True)
class NormalizedAlert:
    alert_id: str
    timestamp: str
    manager_name: str
    rule_id: str
    rule_level: int
    description: str
    agent_id: str
    agent_name: str
    source_ip: str | None
    destination_ip: str | None
    decoder: str
    location: str
    groups: tuple[str, ...]
    mitre_ids: tuple[str, ...]
    signature_id: str | None
    fingerprint: str

    def to_dict(self) -> dict:
        """Return the normalized alert as a dictionary."""
        return asdict(self)


def safe_dict(value) -> dict:
    """Return an empty dictionary for invalid object fields."""
    return value if isinstance(value, dict) else {}


def required_text(value, field: str) -> str:
    """Validate a required text or integer identifier."""
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise NormalizationError(f"Invalid or missing field: {field}")

    result = str(value).strip()

    if not result:
        raise NormalizationError(f"Empty required field: {field}")

    return result


def optional_text(value, default: str = "unknown") -> str:
    """Safely normalize optional text fields."""
    if isinstance(value, str) and value.strip():
        return value.strip()

    return default


def normalize_ip(*values) -> str | None:
    """Return the first valid IP address."""
    for value in values:
        if not isinstance(value, str):
            continue

        try:
            return str(ipaddress.ip_address(value.strip()))
        except ValueError:
            continue

    return None


def normalize_list(value) -> tuple[str, ...]:
    """Normalize optional lists of strings."""
    if not isinstance(value, (list, tuple)):
        return ()

    return tuple(
        dict.fromkeys(
            item.strip()
            for item in value
            if isinstance(item, str) and item.strip()
        )
    )


def normalize_timestamp(value) -> str:
    """Convert a timezone-aware timestamp to UTC."""
    timestamp = required_text(value, "timestamp")

    try:
        parsed = datetime.fromisoformat(timestamp)
    except ValueError as exc:
        raise NormalizationError("Invalid timestamp") from exc

    if parsed.tzinfo is None:
        raise NormalizationError("Timestamp has no timezone")

    return parsed.astimezone(timezone.utc).isoformat(
        timespec="milliseconds"
    )


def normalize_level(value) -> int:
    """Validate the Wazuh rule severity level."""
    if isinstance(value, bool):
        raise NormalizationError("Invalid rule level")

    if isinstance(value, int):
        level = value
    elif isinstance(value, str) and value.isdecimal():
        try:
            level = int(value)
        except ValueError as exc:
            raise NormalizationError("Invalid rule level") from exc
    else:
        raise NormalizationError("Invalid rule level")

    if not 0 <= level <= 16:
        raise NormalizationError("Rule level outside expected range")

    return level


def normalize_alert(raw: dict) -> NormalizedAlert:
    """Convert a raw Wazuh alert into a normalized record."""
    if not isinstance(raw, dict):
        raise NormalizationError("Alert must be a JSON object")

    rule = safe_dict(raw.get("rule"))
    agent = safe_dict(raw.get("agent"))
    manager = safe_dict(raw.get("manager"))
    decoder = safe_dict(raw.get("decoder"))
    data = safe_dict(raw.get("data"))
    mitre = safe_dict(rule.get("mitre"))
    network_alert = safe_dict(data.get("alert"))
    flow = safe_dict(data.get("flow"))

    alert_id = required_text(raw.get("id"), "id")
    timestamp = normalize_timestamp(raw.get("timestamp"))
    manager_name = required_text(
        manager.get("name"), "manager.name"
    )
    rule_id = required_text(rule.get("id"), "rule.id")
    rule_level = normalize_level(rule.get("level"))
    agent_id = required_text(agent.get("id"), "agent.id")

    signature = network_alert.get("signature_id")
    signature_id = None

    if isinstance(signature, (str, int)) and not isinstance(
        signature, bool
    ):
        signature_id = str(signature).strip() or None

    identity = json.dumps(
        [manager_name, alert_id, timestamp],
        separators=(",", ":"),
        ensure_ascii=False,
    )

    fingerprint = hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()

    return NormalizedAlert(
        alert_id=alert_id,
        timestamp=timestamp,
        manager_name=manager_name,
        rule_id=rule_id,
        rule_level=rule_level,
        description=optional_text(rule.get("description")),
        agent_id=agent_id,
        agent_name=optional_text(agent.get("name")),
        source_ip=normalize_ip(
            data.get("srcip"),
            data.get("src_ip"),
            flow.get("src_ip"),
        ),
        destination_ip=normalize_ip(
            data.get("destip"),
            data.get("dest_ip"),
            flow.get("dest_ip"),
        ),
        decoder=optional_text(decoder.get("name")),
        location=optional_text(raw.get("location")),
        groups=normalize_list(rule.get("groups")),
        mitre_ids=normalize_list(mitre.get("id")),
        signature_id=signature_id,
        fingerprint=fingerprint,
    )
