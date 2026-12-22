"""Tests for cleaning, statistics, and written insights."""

from __future__ import annotations

import unittest

from src.analysis.normalize import normalize_commit_activity
from src.analysis.pipeline import prepare_analysis
from src.analysis.statistics import build_language_table


def sample_payload() -> dict:
    """Return a small fake GitHub payload with no network access."""
    return {
        "repository": {
            "name": "demo",
            "full_name": "student/demo",
            "owner": {"login": "student"},
            "description": None,
            "stargazers_count": 4,
            "forks_count": 2,
            "subscribers_count": 1,
            "open_issues_count": 3,
            "size": 128,
            "language": "Python",
            "license": {"name": "MIT License"},
            "default_branch": "main",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-06-01T00:00:00Z",
            "pushed_at": "2024-06-01T00:00:00Z",
            "topics": ["learning"],
            "archived": False,
            "fork": False,
            "has_issues": True,
            "html_url": "https://github.com/student/demo",
            "visibility": "public",
        },
        "languages": {"Python": 75, "HTML": 25},
        "commits": [
            {
                "sha": "abcdef123456",
                "commit": {
                    "message": "Add the first analysis\n\nLonger body",
                    "author": {"name": "Student", "date": "2024-06-01T12:00:00Z"},
                },
                "author": {"login": "student"},
            }
        ],
        "commit_activity": [{"week": 1704067200, "total": 5}],
        "contributors": [{"login": "student", "contributions": 5, "html_url": "https://github.com/student"}],
        "issues": [
            {
                "number": 1,
                "title": "First issue",
                "state": "open",
                "user": {"login": "student"},
                "created_at": "2024-02-01T00:00:00Z",
                "comments": 0,
                "labels": [],
            }
        ],
        "pull_requests": [],
        "tree": [
            {"path": "README.md", "type": "blob", "size": 10},
            {"path": "src", "type": "tree", "size": 0},
            {"path": "src/app.py", "type": "blob", "size": 20},
            {"path": "src/utils.py", "type": "blob", "size": 15},
        ],
        "tree_truncated": False,
        "section_errors": {},
        "warnings": [],
        "rate_limit_remaining": 50,
    }


class AnalysisTests(unittest.TestCase):
    def test_language_shares_sum_to_100(self) -> None:
        frame = build_language_table({"Python": 75, "HTML": 25})
        self.assertAlmostEqual(float(frame["share_percent"].sum()), 100.0, places=1)
        self.assertEqual(frame.iloc[0]["language"], "Python")

    def test_commit_activity_uses_utc_dates(self) -> None:
        rows = normalize_commit_activity([{"week": 1704067200, "total": 5}])
        self.assertEqual(rows[0]["week_start"], "2024-01-01")
        self.assertEqual(rows[0]["commits"], 5)

    def test_prepare_analysis_builds_insights_and_profile(self) -> None:
        analysis = prepare_analysis(sample_payload())
        self.assertEqual(analysis["overview"]["watchers"], 1)
        self.assertEqual(analysis["overview"]["license"], "MIT License")
        self.assertEqual(analysis["activity_source"], "github")
        self.assertEqual(len(analysis["commit_df"]), 1)
        self.assertNotIn("timestamp", analysis["commit_df"].columns)
        self.assertEqual(analysis["file_summary"]["file_count"], 3)
        self.assertEqual(analysis["file_summary"]["top_extension"], ".py")
        self.assertTrue(analysis["insights"])
        self.assertIn("Ready", set(analysis["profile_df"]["status"]))

    def test_recent_sample_is_used_when_weekly_stats_are_missing(self) -> None:
        payload = sample_payload()
        payload["commit_activity"] = None
        analysis = prepare_analysis(payload)
        self.assertEqual(analysis["activity_source"], "recent_sample")
        self.assertFalse(analysis["activity_df"].empty)

    def test_empty_repository_does_not_crash(self) -> None:
        payload = sample_payload()
        payload.update(
            {
                "languages": {},
                "commits": [],
                "commit_activity": [],
                "contributors": [],
                "issues": [],
                "pull_requests": [],
                "tree": [],
            }
        )
        analysis = prepare_analysis(payload)
        self.assertEqual(analysis["activity_source"], "none")
        self.assertTrue(analysis["insights"])
        self.assertTrue(analysis["language_df"].empty)

    def test_failed_section_is_not_described_as_an_empty_repository(self) -> None:
        payload = sample_payload()
        payload["languages"] = {}
        payload["section_errors"] = {"Languages": "GitHub returned status 500."}
        analysis = prepare_analysis(payload)
        combined = " ".join(analysis["insights"]).lower()
        self.assertIn("could not be loaded", combined)
        self.assertNotIn("did not report any languages", combined)


if __name__ == "__main__":
    unittest.main()
