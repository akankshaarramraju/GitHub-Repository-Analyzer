"""Fetch one kind of repository data per function from the GitHub REST API.

GitHub documents these endpoints at https://docs.github.com/en/rest.
Public repositories can be read without a token. A token is only used to
raise the hourly request limit.
"""

from __future__ import annotations

import time
from typing import Any

import requests

from src.config import (
    API_BASE_URL,
    API_VERSION,
    PAGE_SIZE,
    REQUEST_TIMEOUT_SECONDS,
    USER_AGENT,
)
from src.exceptions import GitHubAPIError, GitHubRateLimitError, RepositoryNotFoundError


class GitHubClient:
    """Small wrapper that adds headers, timeouts, and clear error messages."""

    def __init__(self, token: str | None = None) -> None:
        self.rate_limit_remaining: int | None = None
        self._session = requests.Session()
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
            "X-GitHub-Api-Version": API_VERSION,
        }
        cleaned = clean_token(token)
        if cleaned:
            # Bearer tokens are the current GitHub recommendation.
            headers["Authorization"] = f"Bearer {cleaned}"
        self._session.headers.update(headers)

    def fetch_repository(self, owner: str, name: str) -> dict[str, Any]:
        """Return the main repository record used for the overview."""
        _status, payload = self._get(f"/repos/{owner}/{name}", not_found_is_repo=True)
        if not isinstance(payload, dict):
            raise GitHubAPIError("GitHub did not return repository details.")
        return payload

    def fetch_languages(self, owner: str, name: str) -> dict[str, int]:
        """Return language names mapped to the number of bytes GitHub measured."""
        _status, payload = self._get(f"/repos/{owner}/{name}/languages")
        if not isinstance(payload, dict):
            return {}

        languages: dict[str, int] = {}
        for language, count in payload.items():
            try:
                languages[str(language)] = int(count)
            except (TypeError, ValueError):
                continue
        return languages

    def fetch_commits(self, owner: str, name: str) -> list[dict[str, Any]]:
        """Return up to 100 recent commits. An empty repository returns []."""
        # 409 means the Git repository exists but has no commits yet.
        status, payload = self._get(
            f"/repos/{owner}/{name}/commits",
            params={"per_page": PAGE_SIZE},
            soft_statuses={409},
        )
        if status == 409 or not isinstance(payload, list):
            return []
        return payload

    def fetch_commit_activity(self, owner: str, name: str) -> list[dict[str, Any]] | None:
        """Return weekly commit totals for about the last year.

        GitHub calculates this statistic in the background. Status 202 means
        "try again in a moment". None tells the caller to use a fallback.
        """
        status, payload = self._get(
            f"/repos/{owner}/{name}/stats/commit_activity",
            soft_statuses={202, 204},
        )
        if status == 202:
            time.sleep(1.5)
            status, payload = self._get(
                f"/repos/{owner}/{name}/stats/commit_activity",
                soft_statuses={202, 204},
            )
        # 204 is a finished, empty answer. 202 means GitHub is still calculating.
        if status == 204:
            return []
        if status == 202 or not isinstance(payload, list):
            return None
        return payload

    def fetch_contributors(self, owner: str, name: str) -> list[dict[str, Any]]:
        """Return up to 100 contributor accounts and their contribution counts."""
        _status, payload = self._get(
            f"/repos/{owner}/{name}/contributors",
            params={"per_page": PAGE_SIZE},
            soft_statuses={204},
        )
        if not isinstance(payload, list):
            return []
        return payload

    def fetch_issues(self, owner: str, name: str) -> list[dict[str, Any]]:
        """Return recent issues.

        GitHub's issues endpoint also returns pull requests. Those rows are
        removed here so the issues tab does not double-count them.
        """
        _status, payload = self._get(
            f"/repos/{owner}/{name}/issues",
            params={"state": "all", "per_page": PAGE_SIZE},
        )
        if not isinstance(payload, list):
            return []
        return [item for item in payload if isinstance(item, dict) and "pull_request" not in item]

    def fetch_pull_requests(self, owner: str, name: str) -> list[dict[str, Any]]:
        """Return up to 100 pull requests in any state."""
        _status, payload = self._get(
            f"/repos/{owner}/{name}/pulls",
            params={"state": "all", "per_page": PAGE_SIZE},
        )
        if not isinstance(payload, list):
            return []
        return [item for item in payload if isinstance(item, dict)]

    def fetch_tree(self, owner: str, name: str, branch: str) -> tuple[list[dict[str, Any]], bool]:
        """Return files and folders for one branch.

        The boolean is True when GitHub truncated a very large tree.
        """
        if not branch:
            return [], False

        status, payload = self._get(
            f"/repos/{owner}/{name}/git/trees/{branch}",
            params={"recursive": "1"},
            soft_statuses={404, 409},
        )
        if status in {404, 409} or not isinstance(payload, dict):
            return [], False

        tree = payload.get("tree")
        if not isinstance(tree, list):
            return [], False
        items = [item for item in tree if isinstance(item, dict)]
        return items, bool(payload.get("truncated"))

    def _get(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        soft_statuses: set[int] | None = None,
        not_found_is_repo: bool = False,
    ) -> tuple[int, Any]:
        """Send one GET request and translate common failures into app errors."""
        try:
            response = self._session.get(
                f"{API_BASE_URL}{path}",
                params=params,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.Timeout as exc:
            raise GitHubAPIError(
                "GitHub took too long to respond. Check your connection and try again."
            ) from exc
        except requests.RequestException as exc:
            raise GitHubAPIError(
                "The app could not reach GitHub. Check your connection and try again."
            ) from exc

        remaining = response.headers.get("X-RateLimit-Remaining")
        if remaining is not None and remaining.isdigit():
            self.rate_limit_remaining = int(remaining)

        status = response.status_code
        if soft_statuses and status in soft_statuses:
            return status, None

        if status == 404 and not_found_is_repo:
            raise RepositoryNotFoundError(
                "That repository was not found. Check the spelling, or confirm that the repository is public."
            )
        if status == 401:
            raise GitHubAPIError(
                "GitHub rejected the token. Clear the token box for public access, or paste a valid token.",
                status_code=401,
            )
        if status in {403, 429}:
            message = _error_message(response)
            if remaining == "0" or "rate limit" in message.lower():
                raise GitHubRateLimitError(
                    "GitHub rate limit reached. Wait about an hour, or add a personal access token. "
                    "A token raises the limit for public repositories and does not need special permissions."
                )
            raise GitHubAPIError(
                f"GitHub refused the request ({status}). {message}",
                status_code=status,
            )
        if status >= 400:
            raise GitHubAPIError(
                f"GitHub returned status {status}. {_error_message(response)}",
                status_code=status,
            )
        if status == 204 or not response.content:
            return status, None
        try:
            return status, response.json()
        except ValueError as exc:
            raise GitHubAPIError("GitHub returned a response that was not valid JSON.") from exc


def clean_token(token: str | None) -> str | None:
    """Strip spaces and an optional Bearer prefix from a pasted token."""
    if token is None:
        return None
    value = token.strip()
    if value.lower().startswith("bearer "):
        value = value[7:].strip()
    return value or None


def _error_message(response: requests.Response) -> str:
    """Read GitHub's short error message, if it sent one."""
    try:
        payload = response.json()
    except ValueError:
        return "No extra details were provided."
    if isinstance(payload, dict) and payload.get("message"):
        return str(payload["message"])
    return "No extra details were provided."
