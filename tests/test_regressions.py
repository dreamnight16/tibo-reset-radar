"""回归测试：线上标记格式、过期已宣布重置、DST 边界与留出评估点误差。

这些用例对应 2026-12-06 线上页面暴露的两个真实缺陷：
1. aria-label 带 “（已生效）” 后缀后类型解析为空，模型永不运行；
2. 已失效的 pending 窗口仍被当作高置信“已宣布”预测直出。
另外锁定 DST 的 UTC 边界与评估点误差口径，防止指标回退成“预测提前天数”。
"""
from __future__ import annotations

import unittest
from datetime import datetime, timezone
from statistics import mean

from app.predict import predict
from app.sources import normalize_types, parse_status
from app.util import CST, parse_date, us_pacific_offset
from tools.evaluate_forecast import (
    DEFAULT_FIXTURE,
    build_forecasts,
    load_snapshot,
    summarize,
)


def _events_2026() -> list[dict]:
    return [
        {"date": "2026-11-01", "types": ["quota_reset"]},
        {"date": "2026-11-05", "types": ["quota_reset"]},
        {"date": "2026-11-10", "types": ["quota_reset"]},
        {"date": "2026-11-15", "types": ["quota_reset"]},
    ]


class LiveMarkupRegression(unittest.TestCase):
    def test_normalize_types_strips_status_suffix(self):
        self.assertEqual(normalize_types("额度重置（已生效）"), ["quota_reset"])
        self.assertEqual(normalize_types("发重置卡（已生效）"), ["reset_card"])
        self.assertEqual(normalize_types("额度重置（已生效）、重置确认"), ["quota_reset", "confirmed"])
        self.assertEqual(normalize_types("推算重置"), ["inferred_reset"])
        self.assertEqual(normalize_types("推算发卡"), ["inferred_card"])
        self.assertEqual(normalize_types("未知标签（已生效）"), [])

    def test_parse_status_last_reset_is_not_pending(self):
        html = (
            '<section><p>最新进度</p><h2>上一次额度重置：12月3日确认</h2>'
            '<p>Codex 额度重置已完成</p></section>'
        )
        status = parse_status(html)
        self.assertFalse(status["pending"])
        self.assertEqual(status["card_title"], "12月3日确认")

    def test_parse_status_pending_card(self):
        html = '<p>等待生效的重置</p><h2>12月5日 16:00 前</h2>'
        status = parse_status(html)
        self.assertTrue(status["pending"])
        self.assertEqual(status["card_title"], "12月5日 16:00 前")


class AnnouncedWindowRegression(unittest.TestCase):
    def test_rejects_stale_announcement(self):
        now = datetime(2026, 12, 6, 20, 0, tzinfo=CST)
        status = {"pending": True, "window_from": "2026-11-20T16:00:00+08:00"}
        result = predict(_events_2026(), status, now)
        self.assertEqual(result["mode"], "model")
        self.assertNotEqual(result["confidence"], "high")
        self.assertTrue(any("36 小时" in note for note in result["notes"]))

    def test_accepts_recent_announcement(self):
        now = datetime(2026, 12, 6, 20, 0, tzinfo=CST)
        status = {"pending": True, "window_from": "2026-12-06T16:00:00+08:00"}
        result = predict(_events_2026(), status, now)
        self.assertEqual(result["mode"], "announced")
        self.assertEqual(result["confidence"], "high")
        self.assertEqual(result["due_date"], "2026-12-06")


class PacificDstRegression(unittest.TestCase):
    def test_dst_utc_boundaries(self):
        cases = [
            (datetime(2026, 3, 8, 9, 59, tzinfo=timezone.utc), -8),
            (datetime(2026, 3, 8, 10, 0, tzinfo=timezone.utc), -7),
            (datetime(2026, 11, 1, 8, 59, tzinfo=timezone.utc), -7),
            (datetime(2026, 11, 1, 9, 0, tzinfo=timezone.utc), -8),
        ]
        for moment, expected in cases:
            with self.subTest(moment=moment.isoformat()):
                self.assertEqual(us_pacific_offset(moment), expected)


class WalkForwardRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = load_snapshot(DEFAULT_FIXTURE)
        cls.forecasts = build_forecasts(cls.snapshot)

    def test_sample_count_and_no_future_leak(self):
        self.assertEqual(len(self.forecasts), 16)
        parsed = [
            (parse_date(event["date"]), list(event.get("types") or []))
            for event in self.snapshot["events"]
        ]
        parsed.sort(key=lambda item: item[0])
        for forecast in self.forecasts:
            origin_date = parse_date(forecast["origin"])
            self.assertLess(origin_date, parse_date(forecast["actual"]))
            history = [
                {"date": moment.date().isoformat(), "types": types}
                for moment, types in parsed
                if moment <= origin_date
            ]
            replay = predict(history, {}, origin_date.replace(hour=12))
            self.assertEqual(replay["due_date"], forecast["model_due"])

    def test_point_errors_are_due_minus_actual(self):
        for forecast in self.forecasts:
            actual = parse_date(forecast["actual"])
            model_due = parse_date(forecast["model_due"])
            baseline_due = parse_date(forecast["baseline_due"])
            persistence_due = parse_date(forecast["persistence_due"])
            self.assertEqual(forecast["model_error_days"], (model_due.date() - actual.date()).days)
            self.assertEqual(
                forecast["baseline_error_days"], (baseline_due.date() - actual.date()).days
            )
            self.assertEqual(
                forecast["persistence_error_days"],
                (persistence_due.date() - actual.date()).days,
            )
        self.assertTrue(
            any(
                forecast["model_error_days"] != forecast["model_offset_days"]
                for forecast in self.forecasts
            )
        )

    def test_summary_point_metrics_use_errors(self):
        summary = summarize(self.snapshot, self.forecasts, boot=200, seed=20261206)
        for field in ("model", "baseline", "persistence"):
            errors = [abs(f[f"{field}_error_days"]) for f in self.forecasts]
            hits = sum(1 for f in self.forecasts if f[f"{field}_error_days"] == 0)
            within_one = sum(1 for f in self.forecasts if abs(f[f"{field}_error_days"]) <= 1)
            row = summary["point"][field]
            self.assertEqual(row["mae_days"], round(mean(errors), 3))
            self.assertEqual(row["exact_hits"], hits)
            self.assertEqual(row["within_one_day_hits"], within_one)
        expected_diff = mean(
            abs(f["model_error_days"]) - abs(f["baseline_error_days"])
            for f in self.forecasts
        )
        self.assertEqual(
            summary["point"]["mae_model_minus_baseline_days"], round(expected_diff, 3)
        )

    def test_small_sample_verdict(self):
        summary = summarize(self.snapshot, self.forecasts, boot=100, seed=20261206)
        self.assertEqual(summary["forecasts"], 16)
        self.assertEqual(summary["verdict"], "INSUFFICIENT_SAMPLE")


if __name__ == "__main__":
    unittest.main()
