
"""SentinelGuard SOC monitoring dashboard."""

import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.data_access import load_alerts
from dashboard.filters import filter_alerts
from dashboard.investigation import render_investigation

st.set_page_config(
    page_title="SentinelGuard SOC",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

PRIORITIES = ["P1", "P2", "P3", "P4"]

PRIORITY_COLORS = {
    "P1": "#EF4444",
    "P2": "#F97316",
    "P3": "#EAB308",
    "P4": "#22C55E",
}

st.title("🛡️ SentinelGuard SOC")
st.caption(
    "Open-Source Threat Detection and Incident Monitoring"
)

with st.sidebar:
    st.header("SentinelGuard")
    st.caption("Security Operations Center")
    st.divider()

    st.button(
        "Refresh alerts",
        width="stretch",
    )

    st.info("Laboratory environment")
    st.caption("Monitoring access: Read-only")
    st.caption("Investigation updates: Controlled writes")
    st.caption("All alert timestamps are displayed in UTC.")

try:
    alerts = load_alerts()

except (OSError, sqlite3.Error, RuntimeError, ValueError) as exc:
    st.error(
        f"Unable to load security alerts: {type(exc).__name__}"
    )
    st.stop()

if alerts.empty:
    st.warning("No security alerts are available.")
    st.stop()

alerts["timestamp"] = pd.to_datetime(
    alerts["timestamp"],
    utc=True,
    errors="coerce",
)

total_alerts = len(alerts)

with st.sidebar:
    st.divider()
    st.header("Alert Filters")

    selected_priorities = st.multiselect(
        "Priority",
        options=PRIORITIES,
    )

    selected_categories = st.multiselect(
        "Category",
        options=sorted(
            alerts["category"].unique().tolist()
        ),
        format_func=lambda value: (
            value.replace("_", " ").title()
        ),
    )

    selected_agents = st.multiselect(
        "Agent",
        options=sorted(
            alerts["agent_name"].unique().tolist()
        ),
    )

    selected_statuses = st.multiselect(
        "Investigation Status",
        options=[
            "new",
            "investigating",
            "resolved",
            "false_positive",
        ],
    )

    search_query = st.text_input(
        "Search alerts",
        placeholder="Rule ID, IP, description...",
        max_chars=200,
    )

    st.caption(
        "Empty selections include all values."
    )

alerts = filter_alerts(
    alerts,
    priorities=selected_priorities,
    categories=selected_categories,
    agents=selected_agents,
    statuses=selected_statuses,
    search=search_query,
)

st.caption(
    f"Displaying {len(alerts)} of "
    f"{total_alerts} security alerts."
)

if alerts.empty:
    st.warning(
        "No alerts match the selected filters. "
        "Adjust your filters or search query."
    )
    st.stop()


priority_counts = (
    alerts["priority"]
    .value_counts()
    .reindex(PRIORITIES, fill_value=0)
)

st.subheader("Security Overview")

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric("Total Alerts", len(alerts))
col2.metric("Critical (P1)", int(priority_counts["P1"]))
col3.metric("High (P2)", int(priority_counts["P2"]))
col4.metric("Medium (P3)", int(priority_counts["P3"]))
col5.metric("Low (P4)", int(priority_counts["P4"]))

st.divider()

left, right = st.columns(2)

with left:
    st.subheader("Alert Priority Distribution")

    priority_df = (
        priority_counts
        .rename_axis("Priority")
        .reset_index(name="Alerts")
    )

    priority_chart = px.bar(
        priority_df,
        x="Priority",
        y="Alerts",
        color="Priority",
        color_discrete_map=PRIORITY_COLORS,
        category_orders={"Priority": PRIORITIES},
        text="Alerts",
    )

    priority_chart.update_layout(
        showlegend=False,
        height=350,
    )

    st.plotly_chart(
        priority_chart,
        width="stretch",
    )

with right:
    st.subheader("Alert Categories")

    category_df = (
        alerts["category"]
        .value_counts()
        .rename_axis("Category")
        .reset_index(name="Alerts")
    )

    category_df["Category"] = (
        category_df["Category"]
        .str.replace("_", " ")
        .str.title()
    )

    category_chart = px.pie(
        category_df,
        names="Category",
        values="Alerts",
        hole=0.45,
    )

    category_chart.update_layout(height=350)

    st.plotly_chart(
        category_chart,
        width="stretch",
    )

st.divider()

st.subheader("Security Alert Timeline")

timeline = (
    alerts.dropna(subset=["timestamp"])
    .assign(
        hour=lambda df: df["timestamp"].dt.floor("h")
    )
    .groupby(["hour", "priority"])
    .size()
    .reset_index(name="Alerts")
)

if not timeline.empty:
    timeline_chart = px.bar(
        timeline,
        x="hour",
        y="Alerts",
        color="priority",
        color_discrete_map=PRIORITY_COLORS,
        category_orders={"priority": PRIORITIES},
        labels={
            "hour": "Time (UTC)",
            "priority": "Priority",
        },
        barmode="stack",
    )

    timeline_chart.update_layout(height=350)

    st.plotly_chart(
        timeline_chart,
        width="stretch",
    )
else:
    st.info("No valid timestamps available.")

st.divider()

st.subheader("Recent Security Alerts")

display_columns = [
    "timestamp",
    "priority",
    "rule_id",
    "agent_name",
    "description",
    "source_ip",
    "status",
]

recent_alerts = (
    alerts[display_columns]
    .head(25)
    .rename(columns={
        "timestamp": "Timestamp (UTC)",
        "priority": "Priority",
        "rule_id": "Rule ID",
        "agent_name": "Agent",
        "description": "Description",
        "source_ip": "Source IP",
        "status": "Status",
    })
)

st.dataframe(
    recent_alerts,
    width="stretch",
    hide_index=True,
)

st.caption(
    f"Showing {len(recent_alerts)} of {len(alerts)} alerts."
)

st.divider()

render_investigation(alerts)

st.divider()

st.caption(
    "SentinelGuard | Wazuh · Suricata · Python · SQLite · Streamlit"
)
