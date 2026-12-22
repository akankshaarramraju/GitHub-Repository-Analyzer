"""Connect cleaning, statistics, profiling, and insights.

The interface should receive finished tables. It should not need to know
how GitHub names its JSON fields.
"""

from __future__ import annotations

from typing import Any

from src.analysis.insights import generate_insights
from src.analysis.normalize import (
    normalize_commit_activity,
    normalize_commits,
    normalize_contributors,
    normalize_issues,
    normalize_pull_requests,
    normalize_repository,
    normalize_tree,
)
from src.analysis.profiling import build_data_profile
from src.analysis.statistics import (
    as_frame,
    build_activity_from_commits,
    build_extension_table,
    build_language_table,
    build_state_table,
    build_stats_table,
    build_top_folder_table,
    summarize_files,
)


def prepare_analysis(raw: dict[str, Any]) -> dict[str, Any]:
    """Turn one collected API payload into the tables the page renders."""
    section_errors = raw.get("section_errors") or {}
    if not isinstance(section_errors, dict):
        section_errors = {}

    overview = normalize_repository(raw.get("repository") or {})
    language_df = build_language_table(raw.get("languages") or {})
    commit_df = as_frame(
        normalize_commits(raw.get("commits") or []),
        ["sha", "message", "author", "date", "timestamp"],
    )
    contributor_df = as_frame(
        normalize_contributors(raw.get("contributors") or []),
        ["login", "contributions", "profile_url"],
    )
    issue_df = as_frame(
        normalize_issues(raw.get("issues") or []),
        ["number", "title", "state", "author", "created_at", "comments", "labels"],
    )
    pull_request_df = as_frame(
        normalize_pull_requests(raw.get("pull_requests") or []),
        ["number", "title", "state", "author", "created_at", "comments", "labels", "draft"],
    )
    file_df = as_frame(normalize_tree(raw.get("tree") or []), ["path", "type", "size"])

    activity_rows = normalize_commit_activity(raw.get("commit_activity"))
    if activity_rows:
        activity_df = as_frame(activity_rows, ["week_start", "commits"])
        activity_source = "github"
    else:
        activity_df = build_activity_from_commits(commit_df)
        activity_source = "recent_sample" if not activity_df.empty else "none"

    file_summary = summarize_files(file_df)
    profile_df = build_data_profile(
        language_count=len(language_df),
        commit_count=len(commit_df),
        activity_count=len(activity_df),
        activity_source=activity_source,
        contributor_count=len(contributor_df),
        issue_count=len(issue_df),
        pull_request_count=len(pull_request_df),
        file_count=len(file_df),
        tree_truncated=bool(raw.get("tree_truncated")),
        section_errors=section_errors,
    )
    insights = generate_insights(
        overview=overview,
        language_df=language_df,
        activity_df=activity_df,
        activity_source=activity_source,
        contributor_df=contributor_df,
        issue_df=issue_df,
        pull_request_df=pull_request_df,
        file_summary=file_summary,
        section_errors=section_errors,
    )

    return {
        "overview": overview,
        "warnings": list(raw.get("warnings") or []),
        "rate_limit_remaining": raw.get("rate_limit_remaining"),
        "section_errors": section_errors,
        "language_df": language_df,
        "commit_df": commit_df.drop(columns=["timestamp"], errors="ignore"),
        "activity_df": activity_df,
        "activity_source": activity_source,
        "contributor_df": contributor_df,
        "issue_df": issue_df,
        "issue_state_df": build_state_table(issue_df),
        "pull_request_df": pull_request_df,
        "pr_state_df": build_state_table(pull_request_df),
        "file_df": file_df,
        "extension_df": build_extension_table(file_df),
        "top_folder_df": build_top_folder_table(file_df),
        "file_summary": file_summary,
        "stats_df": build_stats_table(overview),
        "profile_df": profile_df,
        "insights": insights,
    }
