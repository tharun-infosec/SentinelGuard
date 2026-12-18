
"""Interactive alert filtering for SentinelGuard."""

import pandas as pd


SEARCH_COLUMNS = [
    "alert_id",
    "rule_id",
    "description",
    "source_ip",
    "destination_ip",
    "agent_name",
    "event_type",
    "category",
]


def filter_alerts(
    alerts,
    priorities=None,
    categories=None,
    agents=None,
    statuses=None,
    search="",
):
    """Return alerts matching the selected filters."""

    filtered = alerts.copy()

    selections = {
        "priority": priorities,
        "category": categories,
        "agent_name": agents,
        "status": statuses,
    }

    for column, values in selections.items():
        if values:
            filtered = filtered[
                filtered[column].isin(values)
            ]

    search = search.strip()

    if search:
        matches = pd.Series(
            False,
            index=filtered.index,
            dtype=bool,
        )

        for column in SEARCH_COLUMNS:
            matches |= (
                filtered[column]
                .astype("string")
                .str.contains(
                    search,
                    case=False,
                    regex=False,
                    na=False,
                )
            )

        filtered = filtered[matches]

    return filtered.copy()
