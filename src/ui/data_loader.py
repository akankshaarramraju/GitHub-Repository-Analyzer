"""Load repository data with a short-lived cache.

Streamlit reruns the script when a visitor clicks a tab or changes a chart
setting. The cache lets those clicks reuse the last GitHub response.
"""

from __future__ import annotations

import os

import streamlit as st

from src.api.collector import collect_repository_data
from src.config import CACHE_TTL_SECONDS
from src.validation.repository import RepoIdentity


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def load_repository_data(owner: str, name: str, token: str) -> dict:
    """Fetch and return one repository payload.

    The token is part of the cache key so a new token can retry after a rate limit.
    """
    identity = RepoIdentity(owner=owner, name=name)
    return collect_repository_data(identity, token or None)


def resolve_token(sidebar_token: str) -> str:
    """Choose a token: sidebar first, then the environment, then Streamlit secrets."""
    typed = sidebar_token.strip()
    if typed:
        return typed

    environment_token = os.getenv("GITHUB_TOKEN", "").strip()
    if environment_token:
        return environment_token

    try:
        secret = st.secrets.get("GITHUB_TOKEN", "")
    except Exception:
        return ""
    return str(secret or "").strip()
