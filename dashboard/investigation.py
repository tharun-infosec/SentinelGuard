
"""Alert investigation and controlled status management interface."""

import json

import pandas as pd
import streamlit as st
from dashboard.status_management import render_status_management

def display_value(value):
    """Format missing alert values safely."""

    if pd.isna(value):
        return "Not available"

    return str(value)


def decode_list(value):
    """Decode stored JSON list fields."""

    try:
        result = json.loads(value)

        if isinstance(result, list):
            return result

    except (TypeError, ValueError):
        pass

    return []


def render_investigation(alerts):
    """Display detailed information for a selected alert."""

    st.subheader("Alert Investigation")

    if alerts.empty:
        st.info("No alerts available for investigation.")
        return

    indexed = alerts.set_index("fingerprint")

    def format_alert(fingerprint):
        row = indexed.loc[fingerprint]

        return (
            f"{row['priority']} | "
            f"Rule {row['rule_id']} | "
            f"{row['agent_name']} | "
            f"{row['alert_id']}"
        )

    selected = st.selectbox(
        "Select an alert to investigate",
        options=indexed.index.tolist(),
        format_func=format_alert,
        key="investigation_alert",
    )

    alert = indexed.loc[selected]

    st.markdown("#### Investigation Summary")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Priority", alert["priority"])
    col2.metric("Severity", alert["severity"].title())
    col3.metric("Wazuh Level", int(alert["rule_level"]))
    col4.metric("Status", alert["status"].title())

    st.markdown("#### Alert Description")
    st.text(display_value(alert["description"]))

    left, right = st.columns(2)

    with left:
        st.markdown("#### Event Information")

        st.json({
            "Alert ID": display_value(alert["alert_id"]),
            "Timestamp (UTC)": display_value(alert["timestamp"]),
            "Rule ID": display_value(alert["rule_id"]),
            "Category": display_value(alert["category"]),
            "Event type": display_value(alert["event_type"]),
            "Decoder": display_value(alert["decoder"]),
            "Log location": display_value(alert["location"]),
        })

    with right:
        st.markdown("#### Asset and Network Information")

        st.json({
            "Manager": display_value(alert["manager_name"]),
            "Agent ID": display_value(alert["agent_id"]),
            "Agent name": display_value(alert["agent_name"]),
            "Source IP": display_value(alert["source_ip"]),
            "Destination IP": display_value(alert["destination_ip"]),
            "Signature ID": display_value(alert["signature_id"]),
        })

    st.markdown("#### MITRE ATT&CK Mapping")

    mitre_ids = decode_list(alert["mitre_ids_json"])

    if mitre_ids:
        for technique in mitre_ids:
            st.code(str(technique), language=None)
    else:
        st.caption("No MITRE technique mapped to this alert.")

    st.markdown("#### Rule Groups")

    groups = decode_list(alert["groups_json"])

    if groups:
        st.text(", ".join(str(group) for group in groups))
    else:
        st.caption("No rule groups available.")

    st.markdown("#### Classification Reason")
    st.text(display_value(alert["reason"]))

    st.markdown("#### Recommended Analyst Action")
    st.info(display_value(alert["recommendation"]))

    with st.expander("Technical Metadata"):
        st.json({
            "Fingerprint": selected,
            "Policy version": display_value(alert["policy_version"]),
            "Ingested at (UTC)": display_value(alert["ingested_at"]),
        })

    st.caption(
        "Rule descriptions and MITRE mappings are detection "
        "context, not proof of successful exploitation."
    )

    st.divider()

    render_status_management(
        selected,
        alert["status"],
    )
