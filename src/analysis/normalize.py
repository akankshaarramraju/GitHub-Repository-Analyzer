"""Convert GitHub JSON into small, consistent records.

The API payloads contain many fields the app never displays. Keeping only
the useful columns makes the analysis code easier to read and test.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def normalize_repository(repository: dict[str, Any]) -> dict[str, Any]:
    """Pick the overview fields and give missing values safe defaults."""
    if not isinstance(repository, dict):
        repository = {}

    owner_block = repository.get("owner")
    owner = ""
    if isinstance(owner_block, dict):
        owner = str(owner_block.get("login") or "")

    full_name = str(repository.get("full_name") or "")
    if not owner and "/" in full_name:
        owner = full_name.split("/", 1)[0]
    name = str(repository.get("name") or "")
    if not full_name and owner and name:
        full_name = f"{owner}/{name}"

    license_block = repository.get("license")
    if isinstance(license_block, dict):
        license_name = str(license_block.get("name") or license_block.get("spdx_id") or "")
    else:
        license_name = ""

    parent = repository.get("parent")
    parent_name = ""
    parent_url = ""
    if isinstance(parent, dict):
        parent_name = str(parent.get("full_name") or "")
        parent_url = str(parent.get("html_url") or "")

    topics_raw = repository.get("topics")
    topics = [str(topic) for topic in topics_raw] if isinstance(topics_raw, list) else []

    created_raw = str(repository.get("created_at") or "")
    html_url = str(repository.get("html_url") or "")
    if not html_url and full_name:
        html_url = f"https://github.com/{full_name}"

    return {
        "name": name or full_name or "Unknown repository",
        "full_name": full_name or "Unknown repository",
        "owner": owner or "Unknown",
        "description": str(repository.get("description") or "").strip(),
        "stars": _as_int(repository.get("stargazers_count")),
        "forks": _as_int(repository.get("forks_count")),
        "watchers": _as_int(repository.get("subscribers_count")),
        # GitHub's open_issues_count includes open pull requests as well as issues.
        "open_issues": _as_int(repository.get("open_issues_count")),
        "size_kb": _as_int(repository.get("size")),
        "size_label": format_size_kb(_as_int(repository.get("size"))),
        "primary_language": str(repository.get("language") or "") or "Not detected",
        "license": license_name or "Not detected",
        "default_branch": str(repository.get("default_branch") or "") or "Unknown",
        "created_at": format_timestamp(created_raw),
        "updated_at": format_timestamp(repository.get("updated_at")),
        "pushed_at": format_timestamp(repository.get("pushed_at")),
        "age_days": age_in_days(created_raw),
        "topics": topics,
        "archived": bool(repository.get("archived")),
        "fork": bool(repository.get("fork")),
        "has_issues": bool(repository.get("has_issues", True)),
        "parent_full_name": parent_name,
        "parent_url": parent_url,
        "html_url": html_url,
        "homepage": str(repository.get("homepage") or "").strip(),
        "visibility": str(repository.get("visibility") or "public"),
    }


def normalize_commits(commits: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Keep the short message, author, date, and a 7-character commit id."""
    rows: list[dict[str, str]] = []
    for item in commits:
        if not isinstance(item, dict):
            continue
        commit = item.get("commit") if isinstance(item.get("commit"), dict) else {}
        author_block = commit.get("author") if isinstance(commit.get("author"), dict) else {}
        github_author = item.get("author") if isinstance(item.get("author"), dict) else {}
        message_lines = str(commit.get("message") or "").strip().splitlines()
        first_line = message_lines[0].strip() if message_lines else "(no message)"
        if len(first_line) > 140:
            first_line = first_line[:137] + "..."
        date = str(author_block.get("date") or "")
        author = str(author_block.get("name") or github_author.get("login") or "Unknown")
        rows.append(
            {
                "sha": str(item.get("sha") or "")[:7],
                "message": first_line,
                "author": author,
                "date": format_timestamp(date),
                "timestamp": date,
            }
        )
    return rows


def normalize_commit_activity(payload: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """Turn GitHub's weekly activity payload into date and commit-count rows."""
    if not payload:
        return []

    rows: list[dict[str, Any]] = []
    for item in payload:
        if not isinstance(item, dict) or not isinstance(item.get("week"), int):
            continue
        week_start = datetime.fromtimestamp(item["week"], tz=timezone.utc).date().isoformat()
        rows.append({"week_start": week_start, "commits": _as_int(item.get("total"))})
    rows.sort(key=lambda row: row["week_start"])
    return rows


def normalize_contributors(contributors: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep login, contribution count, and profile link, largest count first."""
    rows: list[dict[str, Any]] = []
    for item in contributors:
        if not isinstance(item, dict):
            continue
        rows.append(
            {
                "login": str(item.get("login") or "Unknown"),
                "contributions": _as_int(item.get("contributions")),
                "profile_url": str(item.get("html_url") or ""),
            }
        )
    rows.sort(key=lambda row: row["contributions"], reverse=True)
    return rows


def normalize_issues(issues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep the issue columns shown in the issues table."""
    return [_work_item(item, include_draft=False) for item in issues if isinstance(item, dict)]


def normalize_pull_requests(pull_requests: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep the pull request columns, including whether the request is a draft."""
    return [_work_item(item, include_draft=True) for item in pull_requests if isinstance(item, dict)]


def normalize_tree(tree: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Label each tree entry as a file, folder, or submodule."""
    rows: list[dict[str, Any]] = []
    for item in tree:
        if not isinstance(item, dict):
            continue
        path = str(item.get("path") or "")
        if not path:
            continue
        raw_type = item.get("type")
        if raw_type == "tree":
            entry_type = "folder"
        elif raw_type == "commit":
            entry_type = "submodule"
        else:
            entry_type = "file"
        rows.append({"path": path, "type": entry_type, "size": _as_int(item.get("size"))})
    rows.sort(key=lambda row: row["path"].lower())
    return rows


def format_timestamp(value: Any) -> str:
    """Show an ISO timestamp as YYYY-MM-DD, or Unknown when it is missing."""
    text = str(value or "")
    if len(text) >= 10 and text[4:5] == "-" and text[7:8] == "-":
        return text[:10]
    return "Unknown"


def format_size_kb(size_kb: int) -> str:
    """Format GitHub's kilobyte size as KB or MB."""
    if size_kb < 1024:
        return f"{size_kb:,} KB"
    return f"{size_kb / 1024:.1f} MB"


def age_in_days(created_at: str) -> int | None:
    """Return how many whole days have passed since the repository was created."""
    if not created_at:
        return None
    try:
        created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    except ValueError:
        return None
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    return max(0, (datetime.now(timezone.utc) - created).days)


def file_extension(path: str) -> str:
    """Return a simple extension label such as .py or (no extension)."""
    name = path.rsplit("/", 1)[-1]
    if name.startswith(".") and name.count(".") == 1:
        return name.lower()
    if "." not in name:
        return "(no extension)"
    return "." + name.rsplit(".", 1)[-1].lower()


def _work_item(item: dict[str, Any], include_draft: bool) -> dict[str, Any]:
    """Shape one issue or pull request into a table row."""
    user = item.get("user") if isinstance(item.get("user"), dict) else {}
    labels = item.get("labels") if isinstance(item.get("labels"), list) else []
    label_names = [
        str(label.get("name"))
        for label in labels
        if isinstance(label, dict) and label.get("name")
    ]
    row = {
        "number": _as_int(item.get("number")),
        "title": str(item.get("title") or ""),
        "state": str(item.get("state") or "unknown"),
        "author": str(user.get("login") or "Unknown"),
        "created_at": format_timestamp(item.get("created_at")),
        "comments": _as_int(item.get("comments")),
        "labels": ", ".join(label_names),
    }
    if include_draft:
        row["draft"] = "Yes" if item.get("draft") else "No"
    return row


def _as_int(value: Any) -> int:
    """Convert a JSON number to int. Bad values become 0."""
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0
