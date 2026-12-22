"""Write short observations from numbers the analysis step already calculated.

These sentences describe the collected data. They are not a code review and
they do not judge whether a project is good or bad.
"""

from __future__ import annotations

from typing import Any

import pandas as pd


def generate_insights(
    overview: dict[str, Any],
    language_df: pd.DataFrame,
    activity_df: pd.DataFrame,
    activity_source: str,
    contributor_df: pd.DataFrame,
    issue_df: pd.DataFrame,
    pull_request_df: pd.DataFrame,
    file_summary: dict[str, Any],
    section_errors: dict[str, str],
) -> list[str]:
    """Combine the section observations into one list for the Insights tab."""
    failed_sections = list(section_errors)
    insights: list[str] = []

    if len(failed_sections) >= 3:
        names = ", ".join(failed_sections)
        insights.append(
            f"Some sections could not be loaded ({names}). The notes below use only the data that arrived."
        )

    insights.extend(_overview_insights(overview))
    insights.extend(_language_insights(language_df, section_errors, len(failed_sections) >= 3))
    insights.extend(
        _activity_insights(activity_df, activity_source, section_errors, len(failed_sections) >= 3)
    )
    insights.extend(_contributor_insights(contributor_df, section_errors, len(failed_sections) >= 3))
    insights.extend(_work_item_insights("issue", issue_df, overview, section_errors, len(failed_sections) >= 3))
    insights.extend(
        _work_item_insights("pull request", pull_request_df, overview, section_errors, len(failed_sections) >= 3)
    )
    insights.extend(_file_insights(file_summary, section_errors, len(failed_sections) >= 3))
    return insights


def _overview_insights(overview: dict[str, Any]) -> list[str]:
    insights = [
        f"{overview['full_name']} has {overview['stars']:,} stars, {overview['forks']:,} forks, "
        f"and {overview['watchers']:,} watchers."
    ]
    if overview["stars"] > 0 and overview["forks"] > 0:
        ratio = overview["stars"] / overview["forks"]
        insights.append(
            f"There are about {ratio:.1f} stars for every fork. Stars are a rough sign of interest, "
            "and forks are a rough sign that people copied the repository."
        )
    if overview["description"]:
        insights.append(f"The repository description says: {overview['description']}")
    else:
        insights.append(
            "This repository has no description. A one-sentence description helps visitors understand the project."
        )
    if overview["age_days"] is not None and overview["created_at"] != "Unknown":
        insights.append(
            f"It was created on {overview['created_at']} ({overview['age_days']:,} days ago). "
            f"The last push recorded by GitHub was {overview['pushed_at']}."
        )
    if overview["archived"]:
        insights.append("GitHub marks this repository as archived, so it is read-only.")
    if overview["fork"] and overview["parent_full_name"]:
        insights.append(
            f"This repository is a fork of {overview['parent_full_name']}. The counts above describe this fork."
        )
    if overview["license"] == "Not detected":
        insights.append("No license was detected. A license tells other people how they can use the code.")
    else:
        insights.append(f"The detected license is {overview['license']}.")
    return insights


def _language_insights(
    language_df: pd.DataFrame,
    section_errors: dict[str, str],
    collapsed: bool,
) -> list[str]:
    if "Languages" in section_errors:
        if collapsed:
            return []
        return ["Language data could not be loaded, so there is no language breakdown for this run."]
    if language_df.empty:
        return [
            "GitHub did not report any languages. That often happens when a repository is empty "
            "or contains only files GitHub does not classify."
        ]

    top = language_df.iloc[0]
    insights = [
        f"{top['language']} is the largest language at {top['share_percent']:.1f}% "
        f"of the measured bytes ({int(top['bytes']):,} bytes)."
    ]
    if len(language_df) > 1:
        insights.append(f"GitHub detected {len(language_df)} languages in this repository.")
    return insights


def _activity_insights(
    activity_df: pd.DataFrame,
    activity_source: str,
    section_errors: dict[str, str],
    collapsed: bool,
) -> list[str]:
    if activity_source == "none":
        if collapsed:
            return []
        if "Commits" in section_errors or "Commit activity" in section_errors:
            return ["Commit activity could not be loaded, so there is no activity conclusion for this run."]
        return ["No commits were found. The repository may be empty or newly created."]

    total = int(activity_df["commits"].sum())
    window = activity_df.tail(4)
    recent = int(window["commits"].sum())
    latest = activity_df.iloc[-1]
    if activity_source == "recent_sample":
        lead = (
            f"The activity chart is estimated from the recent commit sample, which contains {total:,} commits. "
            "It is not the full repository history."
        )
    else:
        lead = (
            f"GitHub's weekly activity series contains {total:,} commits. "
            "The series covers about one year and includes quiet weeks."
        )

    week_word = "week" if len(window) == 1 else "weeks"
    insights = [
        lead,
        f"The latest week in the chart starts on {latest['week_start']} and has {int(latest['commits']):,} commits. "
        f"The most recent {len(window)} {week_word} in the chart contain {recent:,} commits.",
    ]
    if recent == 0:
        insights.append("The last four weeks in this series have no commits, so recent code activity looks quiet.")
    elif recent >= 10:
        insights.append("The last four weeks include regular commits, so the repository was updated recently.")
    return insights


def _contributor_insights(
    contributor_df: pd.DataFrame,
    section_errors: dict[str, str],
    collapsed: bool,
) -> list[str]:
    if "Contributors" in section_errors:
        if collapsed:
            return []
        return ["Contributor data could not be loaded for this run."]
    if contributor_df.empty:
        return ["No contributors were returned. New repositories sometimes have no contributor list yet."]

    total = int(contributor_df["contributions"].sum())
    top = contributor_df.iloc[0]
    if total <= 0:
        return [f"{len(contributor_df)} contributor records were returned, but the contribution counts were zero."]

    share = top["contributions"] / total * 100
    insights = [
        f"{len(contributor_df)} contributors were returned. {top['login']} has the largest count "
        f"in this set ({int(top['contributions']):,}, about {share:.0f}% of the returned total)."
    ]
    if share >= 80 and len(contributor_df) > 1:
        insights.append(
            "Most of the returned contributions come from one account. That pattern is common for coursework, "
            "personal projects, and small teams."
        )
    return insights


def _work_item_insights(
    kind: str,
    items: pd.DataFrame,
    overview: dict[str, Any],
    section_errors: dict[str, str],
    collapsed: bool,
) -> list[str]:
    label = "Issues" if kind == "issue" else "Pull requests"
    if label in section_errors:
        if collapsed:
            return []
        return [f"{label} could not be loaded, so this run has no {kind} sample."]
    if kind == "issue" and not overview.get("has_issues", True):
        return ["Issues are turned off for this repository."]
    if items.empty:
        return [f"No {kind}s were in the fetched sample."]

    open_count = int((items["state"] == "open").sum())
    closed_count = int((items["state"] == "closed").sum())
    return [
        f"The fetched {kind} sample has {len(items):,} rows: {open_count:,} open and {closed_count:,} closed. "
        "This sample contains at most 100 of the most recently updated items."
    ]


def _file_insights(
    file_summary: dict[str, Any],
    section_errors: dict[str, str],
    collapsed: bool,
) -> list[str]:
    if "Files" in section_errors and file_summary["total_entries"] == 0:
        if collapsed:
            return []
        return ["The file list could not be loaded for this run."]
    if file_summary["total_entries"] == 0:
        return ["No files or folders were listed. The repository may be empty."]

    insights = [
        f"The file listing contains {file_summary['file_count']:,} files and "
        f"{file_summary['folder_count']:,} folders."
    ]
    if file_summary["top_extension"]:
        insights.append(
            f"The most common file extension in that listing is {file_summary['top_extension']} "
            f"({file_summary['top_extension_count']:,} files)."
        )
    return insights
