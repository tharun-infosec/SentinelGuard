"""Build structured SentinelGuard incident reports."""

from datetime import datetime, timezone


REPORT_VERSION = "1.0.0"


def display(value):
    """Convert missing values into readable text."""

    if value is None or value == "":
        return "Not available"

    return str(value)


def build_report(incident):
    """Build a format-independent incident report."""

    alert = incident["alert"]
    investigations = incident["investigations"]
    responses = incident["responses"]

    generated_at = datetime.now(
        timezone.utc
    ).isoformat(timespec="seconds")

    sections = []

    def add_section(title, fields):
        sections.append({
            "title": title,
            "fields": fields,
        })

    add_section(
        "1. Executive Summary",
        [
            ("Description", alert["description"]),
            ("Priority", alert["priority"]),
            ("Severity", alert["severity"]),
            ("Investigation status", alert["status"]),
            ("Category", alert["category"]),
            ("Event type", alert["event_type"]),
            ("Investigation records", len(investigations)),
            ("Associated response records", len(responses)),
            (
                "Environment",
                "Authorized SentinelGuard laboratory",
            ),
        ],
    )

    add_section(
        "2. Alert Identification",
        [
            ("Fingerprint", alert["fingerprint"]),
            ("Alert ID", alert["alert_id"]),
            ("Detection timestamp", alert["timestamp"]),
            ("Ingestion timestamp", alert["ingested_at"]),
            ("Wazuh manager", alert["manager_name"]),
            ("Rule ID", alert["rule_id"]),
            ("Rule level", alert["rule_level"]),
            ("Signature ID", alert["signature_id"]),
        ],
    )

    add_section(
        "3. Affected Asset and Network Details",
        [
            ("Reporting agent ID", alert["agent_id"]),
            ("Reporting agent", alert["agent_name"]),
            ("Source IP", alert["source_ip"]),
            ("Destination IP", alert["destination_ip"]),
            ("Decoder", alert["decoder"]),
            ("Log location", alert["location"]),
        ],
    )

    add_section(
        "4. Classification and MITRE ATT&CK",
        [
            ("Category", alert["category"]),
            ("Event type", alert["event_type"]),
            ("Priority", alert["priority"]),
            ("Severity", alert["severity"]),
            ("Classification reason", alert["reason"]),
            ("Policy version", alert["policy_version"]),
            (
                "Rule groups",
                ", ".join(alert["groups"]) or "None recorded",
            ),
            (
                "MITRE ATT&CK IDs",
                ", ".join(alert["mitre_ids"])
                or "None recorded",
            ),
        ],
    )

    investigation_fields = []

    for item in investigations:

        prefix = f"Record {item['id']}"

        investigation_fields.extend([
            (
                f"{prefix} - Timestamp",
                item["changed_at"],
            ),
            (
                f"{prefix} - Status transition",
                f"{item['previous_status']} "
                f"-> {item['new_status']}",
            ),
            (
                f"{prefix} - Analyst",
                item["analyst"],
            ),
            (
                f"{prefix} - Notes",
                item["notes"],
            ),
        ])

    if not investigation_fields:
        investigation_fields.append((
            "History",
            "No investigation records available",
        ))

    add_section(
        "5. Investigation History",
        investigation_fields,
    )

    response_fields = []

    for item in responses:

        prefix = f"Record {item['id']}"

        response_fields.extend([
            (
                f"{prefix} - Request ID",
                item["request_id"],
            ),
            (
                f"{prefix} - Action",
                item["action"],
            ),
            (
                f"{prefix} - Target",
                item["container_name"],
            ),
            (
                f"{prefix} - Container ID",
                item["container_id"],
            ),
            (
                f"{prefix} - Network",
                item["network_name"],
            ),
            (
                f"{prefix} - Operator",
                item["operator"],
            ),
            (
                f"{prefix} - Reason",
                item["reason"],
            ),
            (
                f"{prefix} - Status",
                item["status"],
            ),
            (
                f"{prefix} - Result",
                item["result"],
            ),
            (
                f"{prefix} - Requested at",
                item["requested_at"],
            ),
            (
                f"{prefix} - Completed at",
                item["completed_at"],
            ),
        ])

    if not response_fields:
        response_fields.append((
            "History",
            "No associated response records retrieved",
        ))

    add_section(
        "6. Associated Response History",
        response_fields,
    )

    add_section(
        "7. Recommended Remediation",
        [
            (
                "Policy recommendation",
                alert["recommendation"],
            ),
            (
                "Execution requirement",
                "Review and authorize actions before execution.",
            ),
        ],
    )

    conclusions = {
        "new": (
            "The alert is awaiting analyst investigation."
        ),
        "investigating": (
            "The alert is currently under investigation."
        ),
        "resolved": (
            "The alert is marked resolved in the "
            "investigation system."
        ),
        "false_positive": (
            "The alert is marked as a false positive "
            "in the investigation system."
        ),
    }

    add_section(
        "8. Incident Conclusion",
        [
            (
                "Current disposition",
                conclusions.get(
                    alert["status"],
                    "Unknown investigation status",
                ),
            ),
            (
                "Response interpretation",
                "Response execution does not independently "
                "establish incident resolution.",
            ),
            (
                "Evidence interpretation",
                "A detection alert alone does not prove "
                "successful exploitation or compromise.",
            ),
        ],
    )

    limitations = [
        (
            "Data consistency",
            "Alert and response databases are read separately.",
        ),
        (
            "Identity assurance",
            "Analyst and operator identities are self-reported.",
        ),
        (
            "Audit scope",
            "Manual actions outside the response application "
            "may not appear in its audit history.",
        ),
        (
            "Report scope",
            "This report reflects stored records at retrieval "
            "time and is not independent forensic proof.",
        ),
    ]

    for warning in incident["warnings"]:
        limitations.append(("Association warning", warning))

    add_section(
        "9. Limitations and Data Quality",
        limitations,
    )

    for section in sections:
        section["fields"] = [
            (label, display(value))
            for label, value in section["fields"]
        ]

    return {
        "title": "SentinelGuard Incident Report",
        "version": REPORT_VERSION,
        "generated_at": generated_at,
        "fingerprint": alert["fingerprint"],
        "alert_id": alert["alert_id"],
        "sections": sections,
    }
