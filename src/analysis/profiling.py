"""Describe how complete the collected dataset is.

A data profile answers a practical question before any chart is trusted:
which sections arrived, which are empty, and which failed to load?
"""

from __future__ import annotations

import pandas as pd


def build_data_profile(
    language_count: int,
    commit_count: int,
    activity_count: int,
    activity_source: str,
    contributor_count: int,
    issue_count: int,
    pull_request_count: int,
    file_count: int,
    tree_truncated: bool,
    section_errors: dict[str, str],
) -> pd.DataFrame:
    """Return one row per collected section."""
    rows = [
        _row(
            "Repository",
            1,
            "Ready",
            "Name, description, stars, forks, watchers, dates, and license.",
        ),
        _row(
            "Languages",
            language_count,
            _status("Languages", language_count, section_errors),
            "Bytes of code GitHub assigned to each language.",
        ),
        _row(
            "Commits",
            commit_count,
            _status("Commits", commit_count, section_errors),
            "Up to 100 of the most recent commits.",
        ),
        _row(
            "Commit activity",
            activity_count,
            _activity_status(activity_count, activity_source, section_errors),
            _activity_note(activity_source),
        ),
        _row(
            "Contributors",
            contributor_count,
            _status("Contributors", contributor_count, section_errors),
            "Up to 100 accounts and contribution counts.",
        ),
        _row(
            "Issues",
            issue_count,
            _status("Issues", issue_count, section_errors),
            "Up to 100 recently updated issues, excluding pull requests.",
        ),
        _row(
            "Pull requests",
            pull_request_count,
            _status("Pull requests", pull_request_count, section_errors),
            "Up to 100 recently updated pull requests.",
        ),
        _row(
            "Files",
            file_count,
            _file_status(file_count, tree_truncated, section_errors),
            "File and folder paths from the default branch.",
        ),
    ]
    return pd.DataFrame(rows)


def _row(section: str, records: int, status: str, notes: str) -> dict[str, object]:
    return {"section": section, "records": records, "status": status, "notes": notes}


def _status(label: str, count: int, section_errors: dict[str, str]) -> str:
    if label in section_errors and count == 0:
        return "Unavailable"
    if label in section_errors:
        return "Partial"
    if count == 0:
        return "Empty"
    return "Ready"


def _activity_status(count: int, source: str, section_errors: dict[str, str]) -> str:
    if source == "recent_sample":
        return "Estimated"
    if "Commit activity" in section_errors and count == 0:
        return "Unavailable"
    if count == 0:
        return "Empty"
    return "Ready"


def _activity_note(source: str) -> str:
    if source == "github":
        return "Weekly totals published by GitHub, including weeks with zero commits."
    if source == "recent_sample":
        return "Counted from the recent commit sample because the yearly statistic was not ready."
    return "No weekly activity was available."


def _file_status(count: int, tree_truncated: bool, section_errors: dict[str, str]) -> str:
    if "Files" in section_errors and count == 0:
        return "Unavailable"
    if tree_truncated or "Files" in section_errors:
        return "Partial"
    if count == 0:
        return "Empty"
    return "Ready"
