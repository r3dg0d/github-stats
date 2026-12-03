#!/usr/bin/env python3
"""Offline tests: python3 tests/test_stats.py"""

import json
import sys
import unittest
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import stats  # noqa: E402

FX = json.loads((ROOT / "tests" / "fixture.json").read_text())


def cal(counts, start=date(2026, 1, 1)):
    from datetime import timedelta
    days = [{"date": (start + timedelta(days=i)).isoformat(), "contributionCount": c} for i, c in enumerate(counts)]
    u = json.loads(json.dumps(FX))
    u["contributionsCollection"]["contributionCalendar"]["weeks"] = [{"contributionDays": days}]
    return u


class Summary(unittest.TestCase):
    def test_totals(self):
        s = stats.summarize(FX)
        self.assertEqual((s["repos"], s["stars"], s["forks"], s["commits"]), (2, 7, 1, 40))
        self.assertEqual(s["langs"][0], ("Rust", 900))

    def test_streaks(self):
        s = stats.summarize(cal([1, 1, 1, 0, 2, 3]))
        self.assertEqual((s["streak"], s["longest"]), (2, 3))

    def test_today_without_contributions_keeps_streak(self):
        s = stats.summarize(cal([1, 1, 0]), today=date(2026, 1, 3))
        self.assertEqual(s["streak"], 2)

    def test_gap_breaks_streak(self):
        s = stats.summarize(cal([1, 0, 0]), today=date(2026, 1, 3))
        self.assertEqual(s["streak"], 0)


class Render(unittest.TestCase):
    def test_svgs_are_well_formed_and_escaped(self):
        s = stats.summarize(FX)
        for fn in (stats.overview_svg, stats.languages_svg, stats.activity_svg):
            svg = fn(s)
            root = ET.fromstring(svg)  # raises on malformed XML / unescaped names
            self.assertTrue(root.tag.endswith("svg"))
            self.assertIn("<title", svg)
            self.assertNotIn("<script", svg.lower())
        self.assertIn("C&lt;++&gt;", stats.languages_svg(s))

    def test_empty_calendar(self):
        u = json.loads(json.dumps(FX))
        u["contributionsCollection"]["contributionCalendar"] = {"totalContributions": 0, "weeks": []}
        ET.fromstring(stats.activity_svg(stats.summarize(u)))


if __name__ == "__main__":
    unittest.main(verbosity=1)
