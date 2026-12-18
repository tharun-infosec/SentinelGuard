
"""Controlled investigation management for the SOC dashboard."""

import sqlite3

from contextlib import closing

import pandas as pd
import streamlit as st

from automation.database import connect_database

from automation.investigation import (
    VALID_STATUSES,
    InvestigationError,
    InvestigationConflict,
    update_alert_status,
    get_investigation_history,
)

from dashboard.data_access import (
    DEFAULT_DB_PATH,
    open_readonly_database,
)


def format_status(value):
    """Convert internal status values to readable labels."""

    return value.replace("_", " ").title()


def render_status_management(fingerprint, current_status):
    """Display controlled status updates and audit history."""

    st.markdown("#### Investigation Management")

    if current_status not in VALID_STATUSES:
        st.error("Unsupported investigation status.")
        return

    flash = st.session_state.pop(
        "investigation_update_message", None
    )

    if flash:
        st.success(flash)

    st.caption(
        "Status changes require an analyst identifier "
        "and investigation notes."
    )

    st.caption(
        "Current status: "
        + format_status(current_status)
    )

    available_statuses = [
        status for status in VALID_STATUSES
        if status != current_status
    ]

    form_key = (
        f"investigation_form_{fingerprint}_{current_status}"
    )

    with st.form(form_key, clear_on_submit=False):

        new_status = st.selectbox(
            "New investigation status",
            options=available_statuses,
            format_func=format_status,
            index=None,
            placeholder="Select a new status",
        )

        analyst = st.text_input(
            "Analyst identifier",
            max_chars=100,
            placeholder="lab-analyst",
        )

        notes = st.text_area(
            "Investigation notes",
            max_chars=2000,
            placeholder="Explain the reason for this update.",
            height=120,
        )

        submitted = st.form_submit_button(
            "Save investigation update",
            width="stretch",
        )

    if submitted:

        if new_status is None:
            st.error("Select a new investigation status.")

        else:
            try:
                path = DEFAULT_DB_PATH.resolve(strict=True)

                with closing(connect_database(path)) as conn:

                    history_id = update_alert_status(
                        conn,
                        fingerprint,
                        current_status,
                        new_status,
                        analyst,
                        notes,
                    )

                st.session_state[
                    "investigation_update_message"
                ] = (
                    "Investigation updated successfully. "
                    f"Audit record: {history_id}."
                )

                st.rerun()

            except InvestigationConflict:
                st.error(
                    "The alert status has changed. "
                    "Refresh alerts and try again."
                )

            except InvestigationError as exc:
                st.error(str(exc))

            except (OSError, sqlite3.Error):
                st.error(
                    "Unable to save the investigation update."
                )

    st.markdown("#### Investigation History")

    try:
        with open_readonly_database() as conn:
            history = get_investigation_history(
                conn,
                fingerprint,
            )

    except (OSError, sqlite3.Error, RuntimeError, ValueError):
        st.error("Unable to retrieve investigation history.")
        return

    if not history:
        st.info("No investigation history recorded yet.")

    else:
        history_df = pd.DataFrame(history)

        history_df["previous_status"] = (
            history_df["previous_status"].map(format_status)
        )

        history_df["new_status"] = (
            history_df["new_status"].map(format_status)
        )

        history_df = history_df.rename(columns={
            "id": "Audit ID",
            "previous_status": "Previous Status",
            "new_status": "New Status",
            "analyst": "Analyst",
            "notes": "Investigation Notes",
            "changed_at": "Changed At (UTC)",
        })

        st.dataframe(
            history_df,
            width="stretch",
            hide_index=True,
        )

        st.caption(
            f"Recorded investigation updates: {len(history)}"
        )

    st.caption(
        "Laboratory audit history. Analyst identifiers "
        "are self-reported and are not authenticated identities."
    )
