"""Calculate the tables that feed the charts and written insights."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.analysis.normalize import file_extension


def as_frame(rows: list[dict[str, Any]], columns: list[str]) -> pd.DataFrame:
    """Build a DataFrame that keeps its columns even when there are zero rows."""
    if not rows:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame(rows, columns=columns)


def build_language_table(languages: dict[str, int]) -> pd.DataFrame:
    """Return languages sorted by bytes, with each language's percentage share."""
    columns = ["language", "bytes", "share_percent"]
    if not languages:
        return pd.DataFrame(columns=columns)

    frame = pd.DataFrame(
        [{"language": name, "bytes": int(count)} for name, count in languages.items()]
    )
    total = int(frame["bytes"].sum())
    if total <= 0:
        frame["share_percent"] = 0.0
    else:
        frame["share_percent"] = (frame["bytes"] / total * 100).round(1)
    return frame.sort_values("bytes", ascending=False).reset_index(drop=True)


def build_activity_from_commits(commits: pd.DataFrame) -> pd.DataFrame:
    """Count fetched commits by week when GitHub's yearly statistic is not ready.

    This is a sample, usually at most 100 commits, so it is not the full history.
    """
    columns = ["week_start", "commits"]
    if commits.empty or "timestamp" not in commits.columns:
        return pd.DataFrame(columns=columns)

    dates = pd.to_datetime(commits["timestamp"], utc=True, errors="coerce")
    working = pd.DataFrame({"date": dates}).dropna()
    if working.empty:
        return pd.DataFrame(columns=columns)

    # W-SUN makes each label the first day of that week.
    week_start = working["date"].dt.tz_convert("UTC").dt.to_period("W-SUN").dt.start_time
    working["week_start"] = week_start.dt.strftime("%Y-%m-%d")
    grouped = (
        working.groupby("week_start", as_index=False)
        .size()
        .rename(columns={"size": "commits"})
        .sort_values("week_start")
        .reset_index(drop=True)
    )
    return grouped


def build_stats_table(overview: dict[str, Any]) -> pd.DataFrame:
    """Return comparable repository counts for the statistics bar chart.

    Size stays out of this table because it is measured in kilobytes, while
    the other numbers are counts. Mixing them would hide the smaller bars.
    """
    return pd.DataFrame(
        [
            {"metric": "Stars", "value": overview["stars"]},
            {"metric": "Forks", "value": overview["forks"]},
            {"metric": "Watchers", "value": overview["watchers"]},
            {"metric": "Open issues", "value": overview["open_issues"]},
        ]
    )


def build_state_table(items: pd.DataFrame) -> pd.DataFrame:
    """Count rows by their open or closed state."""
    if items.empty or "state" not in items.columns:
        return pd.DataFrame(columns=["state", "count"])
    summary = items["state"].value_counts().rename_axis("state").reset_index(name="count")
    return summary.sort_values("state").reset_index(drop=True)


def summarize_files(files: pd.DataFrame) -> dict[str, Any]:
    """Count files, folders, and the most common extension."""
    if files.empty:
        return {
            "total_entries": 0,
            "file_count": 0,
            "folder_count": 0,
            "submodule_count": 0,
            "top_extension": "",
            "top_extension_count": 0,
        }

    file_rows = files[files["type"] == "file"]
    extension_counts: dict[str, int] = {}
    for path in file_rows["path"]:
        label = file_extension(str(path))
        extension_counts[label] = extension_counts.get(label, 0) + 1

    top_extension = ""
    top_count = 0
    if extension_counts:
        top_extension, top_count = max(extension_counts.items(), key=lambda item: item[1])

    return {
        "total_entries": int(len(files)),
        "file_count": int((files["type"] == "file").sum()),
        "folder_count": int((files["type"] == "folder").sum()),
        "submodule_count": int((files["type"] == "submodule").sum()),
        "top_extension": top_extension,
        "top_extension_count": int(top_count),
    }


def build_extension_table(files: pd.DataFrame) -> pd.DataFrame:
    """Count files by extension, largest groups first."""
    columns = ["extension", "files"]
    if files.empty:
        return pd.DataFrame(columns=columns)

    file_rows = files[files["type"] == "file"]
    if file_rows.empty:
        return pd.DataFrame(columns=columns)

    labels = [file_extension(str(path)) for path in file_rows["path"]]
    frame = pd.DataFrame({"extension": labels})
    summary = frame["extension"].value_counts().rename_axis("extension").reset_index(name="files")
    return summary.sort_values("files", ascending=False).reset_index(drop=True)


def build_top_folder_table(files: pd.DataFrame) -> pd.DataFrame:
    """Count entries inside each top-level folder."""
    columns = ["folder", "entries"]
    if files.empty:
        return pd.DataFrame(columns=columns)

    folders = []
    for path in files["path"]:
        parts = str(path).split("/")
        folders.append(parts[0] if len(parts) > 1 else "(root files)")

    frame = pd.DataFrame({"folder": folders})
    summary = frame["folder"].value_counts().rename_axis("folder").reset_index(name="entries")
    return summary.sort_values("entries", ascending=False).reset_index(drop=True)
