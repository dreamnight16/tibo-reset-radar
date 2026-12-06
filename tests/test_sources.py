"""Tests for the aihot.news parsing layer. No network access required."""
import unittest

from app import sources


class NormalizeTypesTest(unittest.TestCase):
    def test_maps_chinese_labels(self):
        self.assertEqual(
            sources.normalize_types("额度重置、重置确认"),
            ["quota_reset", "confirmed"],
        )
        self.assertEqual(sources.normalize_types("发重置卡"), ["reset_card"])

    def test_deduplicates(self):
        self.assertEqual(sources.normalize_types("发重置卡、发重置卡"), ["reset_card"])

    def test_ignores_unknown_and_empty(self):
        self.assertEqual(sources.normalize_types(""), [])
        self.assertEqual(sources.normalize_types("今天"), [])


class ParseEventDatesTest(unittest.TestCase):
    HTML = (
        '<nav aria-label="历史重置记录">'
        '<a href="/codex-reset/history/2026-10-11">2026-10-11</a>'
        '<a href="/codex-reset/history/2026-10-03">2026-10-03</a>'
        '</nav>'
        '<a href="/codex-reset/history/2026-09-01">outside the nav</a>'
    )

    def test_reads_only_the_history_nav_and_sorts_desc(self):
        self.assertEqual(
            sources.parse_event_dates(self.HTML),
            ["2026-10-11", "2026-10-03"],
        )

    def test_returns_empty_without_nav(self):
        self.assertEqual(sources.parse_event_dates("<html></html>"), [])


class ParseCalendarTypesTest(unittest.TestCase):
    HTML = (
        '<a data-day="2026-10-03" aria-label="2026-10-03，额度重置、重置确认"></a>'
        '<a data-day="2026-10-04" aria-label="2026-10-04"></a>'
        '<a data-day="2026-10-12" aria-label="2026-10-12，今天"></a>'
    )

    def test_keeps_only_days_with_event_types(self):
        self.assertEqual(
            sources.parse_calendar_types(self.HTML),
            {"2026-10-03": ["quota_reset", "confirmed"]},
        )


class ParseStatsTest(unittest.TestCase):
    HTML = (
        '<dt class="a">近 90 天额度重置</dt><dd class="num">23 次</dd>'
        '<dt class="a">近 90 天发重置卡</dt><dd class="num">8 次</dd>'
        '<dt class="a">重置间隔中位数</dt><dd class="num">2.7 天</dd>'
        '<dt class="a">上次额度重置</dt><dd class="num">10月11日</dd>'
    )

    def test_extracts_numbers_and_labels(self):
        stats = sources.parse_stats(self.HTML)
        self.assertEqual(stats["resets_90d"], 23.0)
        self.assertEqual(stats["cards_90d"], 8.0)
        self.assertEqual(stats["median_interval_days"], 2.7)
        self.assertEqual(stats["last_reset_label"], "10月11日")

    def test_missing_terms_yield_none(self):
        stats = sources.parse_stats("<html></html>")
        self.assertIsNone(stats["resets_90d"])
        self.assertIsNone(stats["median_interval_days"])


class ParseStatusTest(unittest.TestCase):
    def test_not_pending_when_the_marker_is_present(self):
        html = "<p>当前没有等待生效的重置</p>"
        self.assertFalse(sources.parse_status(html)["pending"])

    def test_pending_requires_waiting_text(self):
        self.assertTrue(sources.parse_status("<p>等待生效</p>")["pending"])
        self.assertFalse(sources.parse_status("<p>普通页面</p>")["pending"])

    def test_reads_schedule_fields_from_the_flight_payload(self):
        html = (
            '\\"precision\\",\\"deadline\\",'
            '\\"from\\",\\"2026-10-11T15:00:00.000+08:00\\",'
            '\\"through\\",\\"北京时间预计 10月11日 15:00 前\\",'
            '\\"scopeLabel\\",\\"Global\\",'
            '\\"audienceZh\\",\\"全球（所有用户）\\"'
        )
        status = sources.parse_status(html)
        self.assertEqual(status["window_from"], "2026-10-11T15:00:00.000+08:00")
        self.assertEqual(status["scope"], "Global")
        self.assertEqual(status["audience"], "全球（所有用户）")


class ParseLatestPostTest(unittest.TestCase):
    def test_extracts_text_time_and_link(self):
        html = (
            "<div><blockquote>重置已到手。全部下发完成。</blockquote>"
            '<footer><time dateTime="2026-10-11T12:01:09.000+08:00">10/11 12:01</time>'
            '<a href="https://x.com/thsottiaux/status/2109132167112782291">在 X 查看</a></footer></div>'
        )
        post = sources.parse_latest_post(html)
        self.assertEqual(post["text"], "重置已到手。全部下发完成。")
        self.assertEqual(post["time"], "10/11 12:01")
        self.assertEqual(post["url"], "https://x.com/thsottiaux/status/2109132167112782291")

    def test_returns_none_without_a_blockquote(self):
        self.assertIsNone(sources.parse_latest_post("<html></html>"))


if __name__ == "__main__":
    unittest.main()
