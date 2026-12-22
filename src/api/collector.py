"""Load every section the app needs for one repository.

If a later request fails, the overview can still be shown. A missing chart
is more useful than a crashed page.
"""

from __future__ import annotations

from typing import Any, Callable

from src.api.github_client import GitHubClient
from src.exceptions import GitHubAPIError, GitHubRateLimitError
from src.validation.repository import RepoIdentity


def collect_repository_data(identity: RepoIdentity, token: str | None = None) -> dict[str, Any]:
    """Fetch repository data and return plain Python structures.

    The returned dictionary still uses GitHub's field names for the main
    repository record. Lists are normalized later, after loading finishes.
    """
    client = GitHubClient(token)
    repository = client.fetch_repository(identity.owner, identity.name)

    state = {"stop": False, "errors": {}}
    owner = identity.owner
    name = identity.name

    languages = _load_section(
        "Languages",
        lambda: client.fetch_languages(owner, name),
        {},
        state,
    )
    commits = _load_section(
        "Commits",
        lambda: client.fetch_commits(owner, name),
        [],
        state,
    )
    commit_activity = _load_section(
        "Commit activity",
        lambda: client.fetch_commit_activity(owner, name),
        None,
        state,
    )
    contributors = _load_section(
        "Contributors",
        lambda: client.fetch_contributors(owner, name),
        [],
        state,
    )
    issues = _load_section(
        "Issues",
        lambda: client.fetch_issues(owner, name),
        [],
        state,
    )
    pull_requests = _load_section(
        "Pull requests",
        lambda: client.fetch_pull_requests(owner, name),
        [],
        state,
    )

    branch = str(repository.get("default_branch") or "")
    tree: list[dict[str, Any]] = []
    tree_truncated = False
    if not branch:
        state["errors"]["Files"] = "No default branch was listed, so files were not requested."
    else:
        tree_result = _load_section(
            "Files",
            lambda: client.fetch_tree(owner, name, branch),
            ([], False),
            state,
        )
        if isinstance(tree_result, tuple) and len(tree_result) == 2:
            tree, tree_truncated = tree_result

    warnings = _warnings_for_display(state["errors"], tree_truncated, commit_activity)
    return {
        "repository": repository,
        "languages": languages if isinstance(languages, dict) else {},
        "commits": commits if isinstance(commits, list) else [],
        "commit_activity": commit_activity if isinstance(commit_activity, list) else None,
        "contributors": contributors if isinstance(contributors, list) else [],
        "issues": issues if isinstance(issues, list) else [],
        "pull_requests": pull_requests if isinstance(pull_requests, list) else [],
        "tree": tree,
        "tree_truncated": bool(tree_truncated),
        "section_errors": state["errors"],
        "warnings": warnings,
        "rate_limit_remaining": client.rate_limit_remaining,
    }


def _load_section(label: str, func: Callable[[], Any], default: Any, state: dict[str, Any]) -> Any:
    """Call one API function and record a section error instead of crashing.

    After a rate limit, later sections are skipped. More requests would only
    receive the same refusal.
    """
    if state["stop"]:
        state["errors"][label] = "Not loaded because the GitHub rate limit was reached."
        return default
    try:
        return func()
    except GitHubRateLimitError:
        state["stop"] = True
        state["errors"][label] = "Not loaded because the GitHub rate limit was reached."
        return default
    except GitHubAPIError as exc:
        state["errors"][label] = exc.message
        return default
    except Exception:
        state["errors"][label] = "This section could not be loaded."
        return default


def _warnings_for_display(
    section_errors: dict[str, str],
    tree_truncated: bool,
    commit_activity: Any,
) -> list[str]:
    """Build the short warnings shown above the tabs."""
    warnings: list[str] = []
    rate_limited = any("rate limit" in message.lower() for message in section_errors.values())
    if rate_limited:
        warnings.append(
            "GitHub rate limit reached before every section loaded. "
            "Wait about an hour, or add a personal access token and analyze again."
        )

    for label, message in section_errors.items():
        if "rate limit" in message.lower():
            continue
        warnings.append(f"{label}: {message}")

    if tree_truncated:
        warnings.append("Files: GitHub returned only part of this repository's file tree.")

    # None means GitHub answered 202 twice. An empty list is a real empty result.
    if commit_activity is None and "Commit activity" not in section_errors:
        warnings.append(
            "Commit activity: GitHub is still calculating weekly statistics. "
            "The activity chart will use the recent commit sample instead."
        )
    return warnings
