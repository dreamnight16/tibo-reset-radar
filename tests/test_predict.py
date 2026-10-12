"""Tests for the forecast engine and timezone helpers. Fully deterministic."""
import unittest
from datetime import datetime, timedelta, timezone

from app import predict
from app.util import CST, us_pacific_offset


def reset_event(date: str, types=None):
    return {"date": date, "types": types or ["quota_reset"]}


def spaced_events(count: int, gap_days: int, start: datetime):
    events = []
    cursor = start
    for _ in range(count):
        events.append(reset_event(cursor.date().isoformat()))
        cursor += timedelta(days=gap_days)
    return events


class PacificOffsetTest(unittest.TestCase):
    def test_dst_is_utc_minus_seven(self):
        self.assertEqual(us_pacific_offset(datetime(2026, 7, 1, 12, tzinfo=timezone.utc)), -7)

    def test_standard_time_is_utc_minus_eight(self):
        self.assertEqual(us_pacific_offset(datetime(2026, 1, 1, 12, tzinfo=timezone.utc)), -8)

    def test_boundaries_around_the_dst_switch(self):
        self.assertEqual(us_pacific_offset(datetime(2026, 3, 8, 12, tzinfo=timezone.utc)), -7)
        self.assertEqual(us_pacific_offset(datetime(2026, 3, 7, 12, tzinfo=timezone.utc)), -8)


class PredictModelTest(unittest.TestCase):
    def setUp(self):
        self.events = spaced_events(10, 3, datetime(2026, 9, 1, tzinfo=CST))
        self.now = datetime(2026, 10, 2, 12, 0, tzinfo=CST)

    def test_uses_the_model_when_nothing_is_announced(self):
        result = predict.predict(self.events, {}, self.now)
        self.assertEqual(result["mode"], "model")
        self.assertEqual(result["sample_size"], 10)
        self.assertIn("probabilities", result)

    def test_probabilities_are_monotonic_and_bounded(self):
        probs = predict.predict(self.events, {}, self.now)["probabilities"]
        for value in probs.values():
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 1.0)
        self.assertLessEqual(probs["h24"], probs["h48"])
        self.assertLessEqual(probs["h48"], probs["h72"])
        self.assertLessEqual(probs["h72"], probs["d7"])

    def test_window_lands_in_the_beijing_morning(self):
        result = predict.predict(self.events, {}, self.now)
        # October is within US DST, so the window is 07:30-12:30 Beijing time.
        self.assertIn("07:30", result["window_label"])
        self.assertIn("12:30", result["window_label"])
        self.assertIn("北京时间", result["window_label"])

    def test_ignores_reset_card_only_events(self):
        events = self.events + [reset_event("2026-10-01", ["reset_card"])]
        self.assertEqual(predict.predict(events, {}, self.now)["sample_size"], 10)

    def test_announced_reset_takes_priority(self):
        status = {
            "pending": True,
            "window_from": "2026-10-14T15:00:00+08:00",
            "window_through": "北京时间预计 10月14日 15:00 前",
            "scope": "Global",
            "audience": "全球（所有用户）",
        }
        result = predict.predict(self.events, status, self.now)
        self.assertEqual(result["mode"], "announced")
        self.assertEqual(result["confidence"], "high")
        self.assertEqual(result["due_date"], "2026-10-14")

    def test_low_confidence_with_too_few_samples(self):
        result = predict.predict([reset_event("2026-10-01")], {}, self.now)
        self.assertEqual(result["confidence"], "low")
        self.assertNotIn("probabilities", result)

    def test_phase_reflects_elapsed_time_against_the_median(self):
        result = predict.predict(self.events, {}, self.now)
        self.assertIn(result["phase"], {"早期", "接近", "临近", "超期"})


if __name__ == "__main__":
    unittest.main()
