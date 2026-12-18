import unittest
from datetime import datetime, timezone
from backend.diagnostics import parse_utc, freshness_label, candle_freshness


class DiagnosticsTests(unittest.TestCase):
    def test_parse_z_timestamp(self):
        value = parse_utc("2026-01-01T00:00:00Z")
        self.assertEqual(value.tzinfo, timezone.utc)

    def test_parse_invalid_timestamp(self):
        self.assertIsNone(parse_utc("not-a-time"))
        self.assertIsNone(parse_utc(None))

    def test_freshness_thresholds(self):
        self.assertEqual(freshness_label(10), "fresh")
        self.assertEqual(freshness_label(60), "delayed")
        self.assertEqual(freshness_label(240), "stale")
        self.assertEqual(freshness_label(None), "unknown")

    def test_malformed_and_non_finite_age_is_unknown(self):
        self.assertEqual(freshness_label("oops"), "unknown")
        self.assertEqual(freshness_label(float("nan")), "unknown")
        self.assertEqual(freshness_label(float("inf")), "unknown")

    def test_clock_mismatch(self):
        self.assertEqual(freshness_label(-1), "clock_mismatch")

    def test_candle_age_accounts_for_timeframe(self):
        now = datetime(2026, 1, 1, 0, 5, tzinfo=timezone.utc)
        result = candle_freshness("2026-01-01T00:00:00Z", now, 300)
        self.assertEqual(result["age_seconds"], 300.0)
        self.assertEqual(result["label"], "fresh")

    def test_invalid_candle_timestamp(self):
        self.assertEqual(candle_freshness("bad"), {"age_seconds": None, "label": "unknown"})


if __name__ == "__main__":
    unittest.main()
