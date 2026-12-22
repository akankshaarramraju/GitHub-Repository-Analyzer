"""Tests for repository URL parsing."""

from __future__ import annotations

import unittest

from src.exceptions import InvalidRepositoryURLError
from src.validation.repository import validate_repository_url


class RepositoryValidationTests(unittest.TestCase):
    def test_https_url(self) -> None:
        identity = validate_repository_url("https://github.com/pandas-dev/pandas")
        self.assertEqual(identity.owner, "pandas-dev")
        self.assertEqual(identity.name, "pandas")

    def test_url_with_git_suffix_and_extra_path(self) -> None:
        identity = validate_repository_url("https://github.com/psf/requests.git/tree/main")
        self.assertEqual(identity.full_name, "psf/requests")

    def test_www_query_and_shorthand(self) -> None:
        with_query = validate_repository_url("https://www.github.com/octocat/Hello-World?tab=readme")
        shorthand = validate_repository_url("octocat/Hello-World")
        self.assertEqual(with_query.full_name, shorthand.full_name)

    def test_ssh_url(self) -> None:
        identity = validate_repository_url("git@github.com:streamlit/streamlit.git")
        self.assertEqual(identity.owner, "streamlit")
        self.assertEqual(identity.name, "streamlit")

    def test_blank_and_non_github_links_are_rejected(self) -> None:
        with self.assertRaises(InvalidRepositoryURLError):
            validate_repository_url("   ")
        with self.assertRaises(InvalidRepositoryURLError):
            validate_repository_url("https://example.com/octocat/Hello-World")
        with self.assertRaises(InvalidRepositoryURLError):
            validate_repository_url("https://github.com/octocat")


if __name__ == "__main__":
    unittest.main()
