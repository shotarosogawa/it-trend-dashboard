#!/usr/bin/env python3
"""Logic tests for collect.py / build_site.py helpers (no network)."""
import collections
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import build_site  # noqa: E402
import collect  # noqa: E402


class TestIndexFmt(unittest.TestCase):
    def test_index_is_not_a_percentage(self):
        self.assertEqual(build_site.index_fmt(473), "指数473（4.73倍）")
        self.assertEqual(build_site.index_fmt(248), "指数248（2.48倍）")
        self.assertEqual(build_site.index_fmt(0), "指数0（0.00倍）")
        self.assertEqual(build_site.index_fmt(None), "—")


class TestEmergingSelection(unittest.TestCase):
    def test_single_author_series_is_excluded(self):
        recent = collections.Counter({"建築設計": 18, "新技術": 9})
        authors = {"建築設計": {"one-person"},
                   "新技術": {"a", "b", "c"}}
        _rising, new = collect.select_emerging(recent, authors, collections.Counter())
        self.assertEqual([t["tag"] for t in new], ["新技術"])

    def test_seasonal_tag_is_excluded(self):
        recent = collections.Counter({"AdventCalendar2026": 30})
        authors = {"AdventCalendar2026": {f"u{i}" for i in range(20)}}
        _rising, new = collect.select_emerging(recent, authors, collections.Counter())
        self.assertEqual(new, [])

    def test_rising_needs_count_prev_and_ratio(self):
        recent = collections.Counter({"環境構築": 11, "本物": 20, "小さい": 6})
        authors = {t: {"a", "b", "c"} for t in recent}
        prev = collections.Counter({"環境構築": 1, "本物": 5, "小さい": 1})
        rising, _new = collect.select_emerging(recent, authors, prev)
        self.assertEqual([t["tag"] for t in rising], ["本物"])


class TestRepoFilter(unittest.TestCase):
    def repo(self, **kw):
        base = {"stargazers_count": 1000, "forks_count": 100,
                "description": "a tool", "archived": False, "disabled": False}
        base.update(kw)
        return base

    def test_low_fork_ratio_excluded(self):
        ok, reason = collect.basic_repo_filter(self.repo(forks_count=5))
        self.assertFalse(ok)
        self.assertEqual(reason, "low_fork_ratio")

    def test_no_description_excluded(self):
        ok, reason = collect.basic_repo_filter(self.repo(description=""))
        self.assertFalse(ok)
        self.assertEqual(reason, "no_description")

    def test_normal_repo_passes(self):
        ok, _ = collect.basic_repo_filter(self.repo())
        self.assertTrue(ok)


class TestClassifyRepo(unittest.TestCase):
    def test_ai_agent_and_rust(self):
        cats = collect.classify_repo(
            "x/rust-anything", "Rewrite your app in Rust",
            ["agent-skills", "claude-code", "migration", "rust"])
        self.assertIn("AIエージェント", cats)
        self.assertIn("Rust移行・最適化", cats)

    def test_credential_tool_flagged(self):
        cats = collect.classify_repo("x/tool", "one-click credential extraction", [])
        self.assertIn("ネットワーク／要警戒", cats)

    def test_unknown_is_other(self):
        self.assertEqual(collect.classify_repo("x/y", "something", []), ["その他"])


if __name__ == "__main__":
    unittest.main()


class TestHistorySeries(unittest.TestCase):
    def test_legacy_format_is_excluded(self):
        snaps = [
            {"generated_at": "2026-12-08", "qiita_counts_since_month_start": {"AI": 10}},
            {"generated_at": "2026-12-12", "qiita_counts_rolling_28d": {"AI": 100, "Go": 5}},
            {"generated_at": "2026-12-16", "qiita_counts_rolling_28d": {"AI": 130}},
        ]
        dates, rows = build_site.history_series(snaps)
        self.assertEqual(dates, ["2026-12-12", "2026-12-16"])
        ai = [r for r in rows if r[0] == "AI"][0]
        self.assertEqual(ai[1], [100, 130])
        self.assertEqual(ai[2], 30)
        go = [r for r in rows if r[0] == "Go"][0]
        self.assertEqual(go[1], [5, None])


class TestHistoryChart(unittest.TestCase):
    def test_chart_renders_polyline(self):
        dates, rows = build_site.history_series([
            {"generated_at": "2026-12-12", "qiita_counts_rolling_28d": {"AI": 100}},
            {"generated_at": "2026-12-16", "qiita_counts_rolling_28d": {"AI": 130}},
        ])
        out = build_site.history_chart(dates, rows)
        self.assertIn("<polyline", out)
        self.assertIn("AI", out)

    def test_chart_handles_single_point(self):
        out = build_site.history_chart(["2026-12-16"], [("AI", [100], None)])
        self.assertIn("まだ少ない", out)
