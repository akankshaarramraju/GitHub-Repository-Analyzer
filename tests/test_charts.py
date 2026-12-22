"""Tests that chart functions return a figure or a clear error."""

from __future__ import annotations

import unittest

import pandas as pd

from src.analysis.statistics import build_language_table
from src.charts.builders import build_custom_chart, language_bar_chart, language_pie_chart


class ChartTests(unittest.TestCase):
    def test_language_charts_can_be_built(self) -> None:
        frame = build_language_table({"Python": 80, "HTML": 15, "CSS": 5})
        self.assertIsNotNone(language_bar_chart(frame))
        self.assertIsNotNone(language_pie_chart(frame))

    def test_custom_chart_rejects_a_text_value_column(self) -> None:
        frame = pd.DataFrame({"label": ["a", "b"], "note": ["one", "two"]})
        with self.assertRaises(ValueError):
            build_custom_chart(frame, "label", "note", "Bar")

    def test_custom_pie_groups_small_slices(self) -> None:
        frame = pd.DataFrame({"label": list("abcdefghi"), "value": list(range(1, 10))})
        _figure, note = build_custom_chart(frame, "label", "value", "Pie")
        self.assertIn("Other", note)


if __name__ == "__main__":
    unittest.main()
