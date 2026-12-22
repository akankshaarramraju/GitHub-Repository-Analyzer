"""Sidebar inputs.

The sidebar collects a URL and an optional token. It does not call GitHub.
"""

from __future__ import annotations

import streamlit as st


def render_sidebar() -> tuple[str, str, bool, bool]:
    """Draw the sidebar and return the URL, token, and button states."""
    st.sidebar.header("Repository")
    st.sidebar.write("Paste a link to a public GitHub repository.")

    url = st.sidebar.text_input(
        "Repository URL",
        key="repo_url",
        placeholder="https://github.com/pandas-dev/pandas",
        help="You can also type owner/repository, for example pandas-dev/pandas.",
    )
    token = st.sidebar.text_input(
        "GitHub token (optional)",
        type="password",
        help=(
            "Public repositories work without a token. "
            "A token raises the hourly request limit. No extra permissions are required."
        ),
    )

    analyze = st.sidebar.button("Analyze repository", type="primary", use_container_width=True)
    clear = st.sidebar.button("Clear results", use_container_width=True)

    st.sidebar.divider()
    st.sidebar.markdown(
        """
**What one analysis loads**

- Repository details
- Languages
- Recent commits and weekly activity
- Contributors
- Issues and pull requests
- Files and folders

Without a token, GitHub allows about **60 requests per hour**.
One analysis uses about **8 requests**.
        """
    )
    st.sidebar.caption("Lists show up to 100 recent records. Star counts and language totals cover the whole repository.")
    return url, token, analyze, clear
