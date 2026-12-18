"""Classify and prioritize normalized SentinelGuard alerts."""

from dataclasses import dataclass, asdict

from automation.normalizer import NormalizedAlert


POLICY_VERSION = "1.0.0"


@dataclass(frozen=True)
class ClassifiedAlert:
    alert: NormalizedAlert
    category: str
    event_type: str
    priority: str
    severity: str
    reason: str
    recommendation: str
    policy_version: str

    def to_dict(self) -> dict:
        """Return a flattened enriched alert dictionary."""
        result = asdict(self)
        original = result.pop("alert")
        return {**original, **result}


RULE_PROFILES = {
    "19004": (
        "security_configuration",
        "sca_summary",
        "Review benchmark results and container applicability.",
    ),
    "19007": (
        "security_configuration",
        "sca_check",
        "Review the reported configuration requirement.",
    ),
    "19008": (
        "security_configuration",
        "sca_check",
        "Review the assessment result and retain evidence.",
    ),
    "19009": (
        "security_configuration",
        "sca_check",
        "Verify whether the benchmark check applies.",
    ),
    "501": (
        "infrastructure",
        "agent_connected",
        "Verify that the connected agent is authorized.",
    ),
    "502": (
        "infrastructure",
        "manager_started",
        "Confirm that the manager startup was expected.",
    ),
    "503": (
        "infrastructure",
        "agent_started",
        "Confirm expected agent startup.",
    ),
    "506": (
        "infrastructure",
        "agent_stopped",
        "Check whether monitoring interruption was planned.",
    ),
    "533": (
        "infrastructure",
        "listening_ports_changed",
        "Review listening services and authorized changes.",
    ),
    "550": (
        "file_integrity",
        "file_modified",
        "Compare the file change with authorized activity.",
    ),
    "553": (
        "file_integrity",
        "file_deleted",
        "Investigate the deletion and verify authorization.",
    ),
    "554": (
        "file_integrity",
        "file_created",
        "Verify the origin and purpose of the new file.",
    ),
    "5710": (
        "authentication",
        "ssh_invalid_user",
        "Review authentication logs and source context.",
    ),
    "5712": (
        "authentication",
        "ssh_failure_correlation",
        "Investigate repeated authentication failures.",
    ),
    "31101": (
        "web_security",
        "http_client_error",
        "Review request patterns and application logs.",
    ),
    "31103": (
        "web_security",
        "sql_injection_signature",
        "Inspect request evidence for possible SQL injection.",
    ),
    "31105": (
        "web_security",
        "xss_signature",
        "Inspect request evidence for possible XSS.",
    ),
    "31151": (
        "web_security",
        "web_error_correlation",
        "Investigate repeated HTTP errors from the source.",
    ),
    "86601": (
        "network_detection",
        "suricata_signature",
        "Review the IDS signature and associated network flow.",
    ),
}


def base_priority(level: int) -> int:
    """Map Wazuh severity to SentinelGuard priority."""
    if level >= 12:
        return 1

    if level >= 8:
        return 2

    if level >= 5:
        return 3

    return 4


def fallback_profile(alert: NormalizedAlert) -> tuple:
    """Classify unfamiliar rules using known rule groups."""
    groups = set(alert.groups)

    if "sca" in groups:
        category = "security_configuration"

    elif "syscheck" in groups:
        category = "file_integrity"

    elif groups.intersection({
        "suricata", "ids"
    }):
        category = "network_detection"

    elif groups.intersection({
        "sshd",
        "authentication_failed",
        "authentication_failures",
        "authentication_success",
    }):
        category = "authentication"

    elif groups.intersection({
        "web", "accesslog", "web_scan"
    }):
        category = "web_security"

    else:
        category = "uncategorized"

    return (
        category,
        "unmapped_rule",
        "Review the original rule and supporting evidence.",
    )


def classify_alert(alert: NormalizedAlert) -> ClassifiedAlert:
    """Apply deterministic classification and priority policy."""

    profile = RULE_PROFILES.get(alert.rule_id)

    if profile is None:
        profile = fallback_profile(alert)

    category, event_type, recommendation = profile

    priority = base_priority(alert.rule_level)

    reasons = [
        f"Original Wazuh level {alert.rule_level}"
    ]

    if (
        alert.rule_id == "86601"
        and alert.signature_id == "1000001"
    ):
        event_type = "lab_test_marker"

        recommendation = (
            "Verify the controlled SentinelGuard IDS test. "
            "This marker alone does not indicate compromise."
        )

        reasons.append("Known SentinelGuard lab test signature")

    elif alert.rule_id in {"5712", "31151"}:
        priority = min(priority, 2)
        reasons.append("Correlated security events")

    elif alert.rule_id in {"31103", "31105"}:
        priority = min(priority, 3)
        reasons.append("Potential web attack signature")

    severity_names = {
        1: "critical",
        2: "high",
        3: "medium",
        4: "low",
    }

    return ClassifiedAlert(
        alert=alert,
        category=category,
        event_type=event_type,
        priority=f"P{priority}",
        severity=severity_names[priority],
        reason="; ".join(reasons),
        recommendation=recommendation,
        policy_version=POLICY_VERSION,
    )
