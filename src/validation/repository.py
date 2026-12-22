"""Turn user input into an owner name and a repository name.

The rest of the app should not have to guess what a GitHub link means.
This module accepts a few common shapes and rejects everything else with
a short message.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from src.exceptions import InvalidRepositoryURLError

# GitHub owner and repository names are letters, numbers, dots, underscores, and hyphens.
_NAME_PATTERN = re.compile(r"[A-Za-z0-9_.-]+")
_MAX_NAME_LENGTH = 100


@dataclass(frozen=True)
class RepoIdentity:
    """The two pieces the GitHub API needs: who owns the repo, and its name."""

    owner: str
    name: str

    @property
    def full_name(self) -> str:
        """Return the owner/name label used throughout the app."""
        return f"{self.owner}/{self.name}"


def validate_repository_url(value: str) -> RepoIdentity:
    """Validate sidebar text and return the repository identity.

    Accepted examples:
    - https://github.com/pandas-dev/pandas
    - https://github.com/pandas-dev/pandas.git
    - github.com/pandas-dev/pandas/tree/main
    - pandas-dev/pandas
    - git@github.com:pandas-dev/pandas.git
    """
    text = value.strip()
    if not text:
        raise InvalidRepositoryURLError(
            "Enter a public GitHub repository URL, for example https://github.com/pandas-dev/pandas."
        )

    if text.startswith("git@github.com:"):
        path = text.split(":", 1)[1]
        return _identity_from_path(path, allow_extra_parts=False)

    lowered = text.lower()
    if "://" in text or "github.com" in lowered or text.startswith("www."):
        if "github.com" not in lowered:
            raise InvalidRepositoryURLError(
                "That link does not point to github.com. Paste a public GitHub repository URL."
            )
        marker = "github.com/"
        index = lowered.find(marker)
        if index == -1:
            raise InvalidRepositoryURLError(
                "Paste a full repository link, such as https://github.com/owner/repository."
            )
        path = text[index + len(marker) :]
        return _identity_from_path(path, allow_extra_parts=True)

    if "/" in text and " " not in text:
        return _identity_from_path(text, allow_extra_parts=False)

    raise InvalidRepositoryURLError(
        "That text is not a repository URL. Use https://github.com/owner/repository or owner/repository."
    )


def _identity_from_path(path: str, allow_extra_parts: bool) -> RepoIdentity:
    """Read owner and repository from the path portion of a URL."""
    # Drop ?query and #fragment, then any trailing slash.
    path = path.split("?", 1)[0].split("#", 1)[0].strip("/")
    parts = [part for part in path.split("/") if part]
    if len(parts) < 2:
        raise InvalidRepositoryURLError(
            "That GitHub link is missing the repository name. Use the form owner/repository."
        )
    if not allow_extra_parts and len(parts) != 2:
        raise InvalidRepositoryURLError(
            "Use only owner/repository. A full link can include extra parts such as /tree/main."
        )

    # Clone links look like owner/repository.git. The API name does not include .git.
    name = parts[1]
    if name.lower().endswith(".git"):
        name = name[:-4]
    return _build_identity(parts[0], name)


def _build_identity(owner: str, name: str) -> RepoIdentity:
    """Reject blank or unusual names before the app calls GitHub."""
    if not _is_accepted_name(owner) or not _is_accepted_name(name):
        raise InvalidRepositoryURLError(
            "The owner or repository name contains characters this app does not accept."
        )
    return RepoIdentity(owner=owner, name=name)


def _is_accepted_name(value: str) -> bool:
    """Return True when a name is safe to place in a GitHub API path."""
    if not value or value in {".", ".."} or len(value) > _MAX_NAME_LENGTH:
        return False
    return _NAME_PATTERN.fullmatch(value) is not None
