"""GitHub Repository Analyzer.

This is the file Streamlit runs. It connects the other modules in four steps:

1. Read the sidebar.
2. Validate the repository URL when the user clicks Analyze.
3. Fetch data from GitHub and turn it into tables, charts, and insights.
4. Draw the page.

The modules under src/ do the actual work. This file should stay short.
"""

from __future__ import annotations

import traceback

import streamlit as st

from src.analysis.pipeline import prepare_analysis
from src.exceptions import AppError
from src.ui.data_loader import load_repository_data, resolve_token
from src.ui.sections import render_page
from src.ui.sidebar import render_sidebar
from src.validation.repository import validate_repository_url


def main() -> None:
    """Run one Streamlit cycle: read input, analyze if asked, then render."""
    st.set_page_config(
        page_title="GitHub Repository Analyzer",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    url, sidebar_token, analyze, clear = render_sidebar()
    if clear:
        st.session_state.pop("analysis", None)
        st.session_state["analysis_error"] = ""
        st.session_state["analysis_trace"] = ""
        st.rerun()

    if analyze:
        _run_analysis(url, resolve_token(sidebar_token))

    render_page(
        error=str(st.session_state.get("analysis_error") or ""),
        trace=str(st.session_state.get("analysis_trace") or ""),
        analysis=st.session_state.get("analysis"),
    )


def _run_analysis(url: str, token: str) -> None:
    """Validate, fetch, and store a finished analysis. Keep the previous result if this run fails."""
    try:
        identity = validate_repository_url(url)
        with st.spinner(f"Collecting data for {identity.full_name}..."):
            raw = load_repository_data(identity.owner, identity.name, token)
        st.session_state["analysis"] = prepare_analysis(raw)
        st.session_state["analysis_error"] = ""
        st.session_state["analysis_trace"] = ""
    except AppError as exc:
        # A bad URL, a missing repository, or a rate limit should not erase a result
        # that was already on screen, and it should not crash the app.
        st.session_state["analysis_error"] = exc.message
        st.session_state["analysis_trace"] = ""
    except Exception:
        st.session_state["analysis_error"] = (
            "Something unexpected went wrong. Check the repository link and your connection, then try again."
        )
        st.session_state["analysis_trace"] = traceback.format_exc()


if __name__ == "__main__":
    main()
