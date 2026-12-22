"""Draw the welcome page and the analysis tabs."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from src.charts.builders import (
    CHART_TYPES,
    build_custom_chart,
    category_bar_chart,
    commit_activity_chart,
    contributor_bar_chart,
    default_axes,
    language_bar_chart,
    language_pie_chart,
    list_chart_datasets,
    repository_stats_chart,
    state_bar_chart,
)
from src.config import MAX_BAR_ROWS, MAX_FILE_ROWS_DISPLAY

EXAMPLES: list[tuple[str, str]] = [
    ("Streamlit", "https://github.com/streamlit/streamlit"),
    ("pandas", "https://github.com/pandas-dev/pandas"),
    ("Requests", "https://github.com/psf/requests"),
    ("Hello World", "https://github.com/octocat/Hello-World"),
]


def render_page(error: str, trace: str, analysis: dict[str, Any] | None) -> None:
    """Draw the full page from an optional error and an optional analysis."""
    _render_header()
    if error:
        st.error(error)
    if trace:
        with st.expander("Technical details"):
            st.code(trace)

    if analysis is None:
        render_welcome()
        return

    _render_status(analysis)
    overview = analysis["overview"]
    tabs = st.tabs(
        [
            "Overview",
            "Languages",
            "Commits",
            "Contributors",
            "Issues and pull requests",
            "Files",
            "Insights",
            "Custom charts",
        ]
    )
    with tabs[0]:
        render_overview(analysis)
    with tabs[1]:
        render_languages(analysis["language_df"])
    with tabs[2]:
        render_commits(analysis["commit_df"], analysis["activity_df"], analysis["activity_source"])
    with tabs[3]:
        render_contributors(analysis["contributor_df"])
    with tabs[4]:
        render_work_items(overview, analysis)
    with tabs[5]:
        render_files(overview, analysis)
    with tabs[6]:
        render_insights(analysis["insights"])
    with tabs[7]:
        render_custom_charts(analysis)


def render_welcome() -> None:
    """Explain the app before the first successful analysis."""
    st.info("Enter a repository URL in the sidebar, then click Analyze repository.")
    st.subheader("Try a public repository")
    st.write("Clicking an example only fills the sidebar. You still choose when to analyze it.")

    # on_click runs before the next rerun, which is the safe time to change a widget value.
    columns = st.columns(len(EXAMPLES))
    for column, (label, url) in zip(columns, EXAMPLES):
        column.button(
            label,
            key=f"example-{label}",
            use_container_width=True,
            on_click=_set_example_url,
            args=(url,),
        )

    st.subheader("What you will get")
    st.markdown(
        """
- An overview of stars, forks, watchers, issues, license, and description
- Language totals, with a bar chart and a pie chart
- Recent commits and a line chart of commit activity
- Contributor counts
- A sample of issues and pull requests
- The repository file and folder structure
- Short written observations generated from those numbers
- A custom chart builder for the tables above
        """
    )


def render_overview(analysis: dict[str, Any]) -> None:
    """Show the main repository facts and the data profile."""
    overview = analysis["overview"]
    title_column, link_column = st.columns([4, 1])
    title_column.subheader(overview["full_name"])
    link_column.link_button("Open on GitHub", overview["html_url"], use_container_width=True)

    st.caption(
        f"Owner: {overview['owner']}  ·  Created {overview['created_at']}  ·  "
        f"Updated {overview['updated_at']}  ·  Last push {overview['pushed_at']}"
    )

    if overview["archived"]:
        st.warning("This repository is archived. GitHub keeps archived repositories read-only.")
    if overview["fork"]:
        if overview["parent_full_name"]:
            st.info(f"This repository is a fork of {overview['parent_full_name']}.")
        else:
            st.info("This repository is a fork. The numbers below describe this fork.")

    if overview["description"]:
        st.write(overview["description"])
    else:
        st.info("This repository does not have a description.")

    if overview["topics"]:
        st.write(" ".join(f"`{topic}`" for topic in overview["topics"]))
    if overview["homepage"].startswith(("http://", "https://")):
        st.markdown(f"Homepage: [{overview['homepage']}]({overview['homepage']})")

    counts = st.columns(4)
    counts[0].metric("Stars", f"{overview['stars']:,}")
    counts[1].metric("Forks", f"{overview['forks']:,}")
    counts[2].metric("Watchers", f"{overview['watchers']:,}")
    counts[3].metric("Open issues", f"{overview['open_issues']:,}")
    st.caption("GitHub's open issue count includes open pull requests.")

    details = st.columns(4)
    details[0].metric("Primary language", overview["primary_language"])
    details[1].metric("License", overview["license"])
    details[2].metric("Size", overview["size_label"])
    details[3].metric("Default branch", overview["default_branch"])

    st.subheader("Repository statistics")
    _show_figure(repository_stats_chart(analysis["stats_df"]))
    st.caption("Size stays in the metric above because it uses kilobytes, not a count of people or issues.")

    with st.expander("Data profile: what was collected"):
        st.write(
            "Use this table to see which sections are ready, empty, estimated, or unavailable "
            "before you trust a chart."
        )
        _show_table(analysis["profile_df"])


def render_languages(language_df: pd.DataFrame) -> None:
    """Show language totals, a bar chart, and a pie chart."""
    st.subheader("Programming languages")
    if language_df.empty:
        st.info("GitHub did not report any languages for this repository.")
        return

    if int(language_df["bytes"].sum()) <= 0:
        st.info("Language names were found, but the byte counts were zero.")
        _show_table(language_df)
        return

    _show_chart_pair(
        language_bar_chart(language_df),
        language_pie_chart(language_df),
    )
    if len(language_df) > MAX_BAR_ROWS:
        st.caption(f"The bar chart shows the {MAX_BAR_ROWS} largest languages. The table includes all of them.")
    _show_table(language_df)


def render_commits(commit_df: pd.DataFrame, activity_df: pd.DataFrame, activity_source: str) -> None:
    """Show the activity line chart and the recent commit table."""
    st.subheader("Commit activity")
    if activity_df.empty:
        st.info("No commit activity is available. The repository may not have any commits yet.")
    else:
        _show_figure(commit_activity_chart(activity_df))
        if activity_source == "github":
            st.caption("This line uses GitHub's weekly statistic for about the last year, including weeks with no commits.")
        elif activity_source == "recent_sample":
            st.caption("GitHub's yearly statistic was not ready, so this line counts only the recent commits fetched below.")

    st.subheader("Recent commits")
    if commit_df.empty:
        st.info("No commits were returned.")
        return
    st.caption("The table shows up to 100 of the newest commits, not the full history of a large repository.")
    _show_table(commit_df)


def render_contributors(contributor_df: pd.DataFrame) -> None:
    """Show contributor counts and a bar chart."""
    st.subheader("Contributors")
    if contributor_df.empty:
        st.info("No contributors were returned for this repository.")
        return

    _show_figure(contributor_bar_chart(contributor_df))
    if len(contributor_df) > MAX_BAR_ROWS:
        st.caption(f"The chart shows the {MAX_BAR_ROWS} largest contribution counts. The table includes everyone who was returned.")
    st.caption("GitHub's contribution count is based on commits the API attributes to each account.")
    _show_table(
        contributor_df,
        column_config={"profile_url": st.column_config.LinkColumn("Profile")},
    )


def render_work_items(overview: dict[str, Any], analysis: dict[str, Any]) -> None:
    """Show issue and pull request samples."""
    st.subheader("Issues")
    if not overview.get("has_issues", True):
        st.info("Issues are turned off for this repository.")
    else:
        _render_state_section(
            analysis["issue_df"],
            analysis["issue_state_df"],
            "Issues by state",
            "No issues were in the fetched sample.",
        )

    st.subheader("Pull requests")
    _render_state_section(
        analysis["pull_request_df"],
        analysis["pr_state_df"],
        "Pull requests by state",
        "No pull requests were in the fetched sample.",
    )
    st.caption("Each table contains at most 100 of the most recently updated items.")


def render_files(overview: dict[str, Any], analysis: dict[str, Any]) -> None:
    """Show folder structure, extension counts, and a path table."""
    st.subheader("Files and folders")
    summary = analysis["file_summary"]
    if summary["total_entries"] == 0:
        st.info(f"No files were listed for the {overview['default_branch']} branch.")
        return

    counts = st.columns(3)
    counts[0].metric("Files", f"{summary['file_count']:,}")
    counts[1].metric("Folders", f"{summary['folder_count']:,}")
    counts[2].metric("Listed paths", f"{summary['total_entries']:,}")
    if summary["submodule_count"]:
        st.caption(f"The listing also includes {summary['submodule_count']:,} submodule entries.")

    left, right = st.columns(2)
    if not analysis["extension_df"].empty:
        with left:
            _show_figure(category_bar_chart(analysis["extension_df"], "extension", "files", "Files by extension"))
    if not analysis["top_folder_df"].empty:
        with right:
            _show_figure(category_bar_chart(analysis["top_folder_df"], "folder", "entries", "Top-level folders"))

    st.subheader("Paths")
    file_df = analysis["file_df"]
    if len(file_df) > MAX_FILE_ROWS_DISPLAY:
        st.caption(f"Showing the first {MAX_FILE_ROWS_DISPLAY:,} of {len(file_df):,} paths. Counts above use the full listing.")
        _show_table(file_df.head(MAX_FILE_ROWS_DISPLAY))
    else:
        _show_table(file_df)


def render_insights(insights: list[str]) -> None:
    """Show the automatically written observations."""
    st.subheader("Observations")
    st.write("These notes are generated from the numbers in the other tabs.")
    if not insights:
        st.info("There is not enough data to write observations for this repository.")
        return
    for index, insight in enumerate(insights, start=1):
        st.markdown(f"**{index}.** {insight}")


def render_custom_charts(analysis: dict[str, Any]) -> None:
    """Let the visitor choose a table, two columns, and a chart type."""
    st.subheader("Custom chart builder")
    st.write("Choose a table the app has already prepared, then choose the columns and chart type.")

    datasets = list_chart_datasets(analysis)
    if not datasets:
        st.info("This repository does not have enough loaded data for a custom chart yet.")
        return

    names = list(datasets)
    selected = st.selectbox("Data", names)
    frame = datasets[selected]
    x_default, y_default = default_axes(frame)
    columns = list(frame.columns)

    control_columns = st.columns(3)
    x_column = control_columns[0].selectbox("Category or date column", columns, index=_index(columns, x_default))
    y_column = control_columns[1].selectbox("Number column", columns, index=_index(columns, y_default))
    chart_type = control_columns[2].selectbox("Chart type", CHART_TYPES)

    try:
        figure, note = build_custom_chart(frame, x_column, y_column, chart_type)
    except ValueError as exc:
        st.warning(str(exc))
        return

    if note:
        st.caption(note)
    _show_figure(figure)
    _show_table(frame)


def _render_header() -> None:
    st.title("GitHub Repository Analyzer")
    st.write(
        "Explore a public GitHub repository: summary statistics, languages, commits, "
        "contributors, issues, files, and short written observations."
    )


def _render_status(analysis: dict[str, Any]) -> None:
    overview = analysis["overview"]
    st.success(f"Analysis ready for {overview['full_name']}.")
    for warning in analysis["warnings"]:
        st.warning(warning)
    remaining = analysis.get("rate_limit_remaining")
    if isinstance(remaining, int):
        st.caption(f"GitHub API requests remaining this hour: {remaining}.")


def _render_state_section(
    items: pd.DataFrame,
    state_df: pd.DataFrame,
    chart_title: str,
    empty_message: str,
) -> None:
    if items.empty:
        st.info(empty_message)
        return
    if not state_df.empty:
        _show_figure(state_bar_chart(state_df, chart_title))
    _show_table(items)


def _show_figure(figure: Any) -> None:
    """Draw a chart, and keep the page alive if one figure cannot be rendered."""
    try:
        st.plotly_chart(figure, use_container_width=True)
    except Exception:
        st.warning("This chart could not be drawn from the available data.")


def _show_chart_pair(left_figure: Any, right_figure: Any) -> None:
    left, right = st.columns(2)
    with left:
        _show_figure(left_figure)
    with right:
        _show_figure(right_figure)


def _show_table(frame: pd.DataFrame, column_config: dict | None = None) -> None:
    st.dataframe(frame, use_container_width=True, hide_index=True, column_config=column_config)


def _set_example_url(url: str) -> None:
    """Store an example link in the sidebar input."""
    st.session_state["repo_url"] = url


def _index(options: list[str], value: str) -> int:
    if value in options:
        return options.index(value)
    return 0
