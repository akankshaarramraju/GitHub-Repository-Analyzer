"""Build Plotly charts from analysis tables.

These functions return figures. The Streamlit layer decides where to draw them.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.config import MAX_BAR_ROWS, MAX_PIE_SLICES, PRIMARY_COLOR

CHART_TYPES = ["Bar", "Horizontal bar", "Line", "Pie"]


def list_chart_datasets(analysis: dict) -> dict[str, pd.DataFrame]:
    """Return named tables that are safe to offer in the custom chart builder."""
    contributors = analysis["contributor_df"].drop(columns=["profile_url"], errors="ignore")
    candidates = {
        "Programming languages": analysis["language_df"],
        "Weekly commit activity": analysis["activity_df"],
        "Contributor contributions": contributors,
        "Repository statistics": analysis["stats_df"],
        "Issues by state": analysis["issue_state_df"],
        "Pull requests by state": analysis["pr_state_df"],
        "File extensions": analysis["extension_df"],
        "Top-level folders": analysis["top_folder_df"],
    }
    datasets: dict[str, pd.DataFrame] = {}
    for name, frame in candidates.items():
        if isinstance(frame, pd.DataFrame) and not frame.empty:
            datasets[name] = frame.copy()
    return datasets


def default_axes(frame: pd.DataFrame) -> tuple[str, str]:
    """Pick a category column and a numeric column as the starting selection."""
    numeric = [column for column in frame.columns if pd.api.types.is_numeric_dtype(frame[column])]
    other = [column for column in frame.columns if column not in numeric]
    x_column = other[0] if other else str(frame.columns[0])
    y_column = numeric[0] if numeric else str(frame.columns[-1])
    return x_column, y_column


def language_bar_chart(language_df: pd.DataFrame) -> go.Figure:
    """Bar chart of the largest languages by bytes."""
    plot_df = language_df.head(MAX_BAR_ROWS)
    figure = px.bar(
        plot_df,
        x="language",
        y="bytes",
        labels={"language": "Language", "bytes": "Bytes"},
        title="Programming languages by size",
    )
    return _style(figure, "Bytes of code GitHub attributed to each language")


def language_pie_chart(language_df: pd.DataFrame) -> go.Figure:
    """Pie chart of language share. Small languages are grouped as Other."""
    plot_df = _collapse_slices(language_df, "language", "bytes", MAX_PIE_SLICES)
    figure = px.pie(
        plot_df,
        names="language",
        values="bytes",
        title="Language distribution",
    )
    figure.update_traces(textposition="inside", textinfo="percent")
    figure.update_layout(legend_title_text="Language")
    return _style(figure)


def commit_activity_chart(activity_df: pd.DataFrame) -> go.Figure:
    """Line chart of commit counts over time."""
    figure = px.line(
        activity_df,
        x="week_start",
        y="commits",
        markers=True,
        labels={"week_start": "Week starting", "commits": "Commits"},
        title="Commit activity",
    )
    figure.update_traces(line_color=PRIMARY_COLOR)
    return _style(figure)


def contributor_bar_chart(contributor_df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart of the largest contributor counts."""
    plot_df = contributor_df.head(MAX_BAR_ROWS).iloc[::-1]
    figure = px.bar(
        plot_df,
        x="contributions",
        y="login",
        orientation="h",
        labels={"login": "Contributor", "contributions": "Contributions"},
        title="Contributor contributions",
    )
    return _style(figure, "Counts come from the contributors returned by GitHub")


def repository_stats_chart(stats_df: pd.DataFrame) -> go.Figure:
    """Bar chart of stars, forks, watchers, and open issues."""
    figure = px.bar(
        stats_df,
        x="metric",
        y="value",
        labels={"metric": "Metric", "value": "Count"},
        title="Repository statistics",
    )
    return _style(figure, "Open issues here include open pull requests, because GitHub counts them together")


def state_bar_chart(state_df: pd.DataFrame, title: str) -> go.Figure:
    """Bar chart for open and closed counts."""
    figure = px.bar(
        state_df,
        x="state",
        y="count",
        labels={"state": "State", "count": "Count"},
        title=title,
    )
    return _style(figure)


def category_bar_chart(frame: pd.DataFrame, x_column: str, y_column: str, title: str) -> go.Figure:
    """Generic bar chart used for extensions and top-level folders."""
    plot_df = frame.head(MAX_BAR_ROWS)
    figure = px.bar(
        plot_df,
        x=x_column,
        y=y_column,
        labels={x_column: x_column.replace("_", " ").title(), y_column: y_column.title()},
        title=title,
    )
    return _style(figure)


def build_custom_chart(
    frame: pd.DataFrame,
    x_column: str,
    y_column: str,
    chart_type: str,
) -> tuple[go.Figure, str]:
    """Build a chart from the columns the user selected.

    Returns the figure and a short note about any rows that were grouped or omitted.
    """
    if frame.empty:
        raise ValueError("There is no data for that chart.")
    if x_column not in frame.columns or y_column not in frame.columns:
        raise ValueError("Choose both a category column and a number column.")
    if chart_type not in CHART_TYPES:
        raise ValueError("Choose a bar, horizontal bar, line, or pie chart.")

    working = frame[[x_column, y_column]].copy()
    working[y_column] = pd.to_numeric(working[y_column], errors="coerce")
    working = working.dropna(subset=[y_column])
    if working.empty:
        raise ValueError(f"The column '{y_column}' does not contain numbers, so it cannot be plotted.")

    working[x_column] = working[x_column].astype(str)
    note = ""

    if chart_type == "Pie":
        if (working[y_column] < 0).any():
            raise ValueError("Pie charts need zero or positive numbers.")
        plot_df = _collapse_slices(working, x_column, y_column, MAX_PIE_SLICES)
        if len(working) > MAX_PIE_SLICES:
            note = f"The pie chart shows the {MAX_PIE_SLICES} largest slices. The rest are grouped as Other."
        figure = px.pie(plot_df, names=x_column, values=y_column, title=f"{y_column} by {x_column}")
        figure.update_traces(textposition="inside", textinfo="percent")
        return _style(figure), note

    if chart_type == "Line":
        plot_df = working.sort_values(x_column)
        figure = px.line(plot_df, x=x_column, y=y_column, markers=True, title=f"{y_column} over {x_column}")
        figure.update_traces(line_color=PRIMARY_COLOR)
        return _style(figure), note

    plot_df = working.sort_values(y_column, ascending=False)
    if len(plot_df) > MAX_BAR_ROWS:
        plot_df = plot_df.head(MAX_BAR_ROWS)
        note = f"Showing the {MAX_BAR_ROWS} largest values."

    if chart_type == "Horizontal bar":
        # The last row is drawn at the top, so reverse after cutting to the largest values.
        plot_df = plot_df.iloc[::-1]
        figure = px.bar(
            plot_df,
            x=y_column,
            y=x_column,
            orientation="h",
            title=f"{y_column} by {x_column}",
        )
        return _style(figure), note

    figure = px.bar(plot_df, x=x_column, y=y_column, title=f"{y_column} by {x_column}")
    return _style(figure), note


def _collapse_slices(frame: pd.DataFrame, name_column: str, value_column: str, limit: int) -> pd.DataFrame:
    """Keep the largest slices and add the remainder as Other."""
    ordered = frame.sort_values(value_column, ascending=False)
    if len(ordered) <= limit:
        return ordered
    head = ordered.head(limit).copy()
    other_total = ordered.iloc[limit:][value_column].sum()
    other = pd.DataFrame([{name_column: "Other", value_column: other_total}])
    return pd.concat([head, other], ignore_index=True)


def _style(figure: go.Figure, subtitle: str = "") -> go.Figure:
    """Apply one visual style so every chart looks like part of the same app."""
    figure.update_traces(marker_color=PRIMARY_COLOR, selector={"type": "bar"})
    title_text = ""
    title_obj = figure.layout.title
    if title_obj is not None and getattr(title_obj, "text", None):
        title_text = str(title_obj.text)

    title: dict[str, object] = {"text": title_text}
    if subtitle:
        title["subtitle"] = {"text": subtitle, "font": {"size": 13}}

    figure.update_layout(
        template="plotly_white",
        height=460,
        margin={"l": 10, "r": 10, "t": 80 if subtitle else 60, "b": 10},
        title=title,
    )
    return figure
