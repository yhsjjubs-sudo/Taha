import unittest
from backend.analysis import analyze, ema, rsi, atr, combine_timeframes, market_structure, confluence_score


def sample_rows(n=100):
    rows = []
    price = 2000.0
    for i in range(n):
        op = price
        cl = price + 0.25
        rows.append({
            "time": f"2026-01-01T00:{i % 60:02d}:00+00:00",
            "open": op,
            "high": cl + 0.1,
            "low": op - 0.1,
            "close": cl,
        })
        price = cl
    return rows


class AnalysisTests(unittest.TestCase):
    def test_ema_returns_none_when_insufficient(self):
        self.assertIsNone(ema([1, 2, 3], 5))

    def test_ema_seeded_with_simple_average(self):
        self.assertAlmostEqual(ema([1, 2, 3, 4], 3), 3.0)

    def test_ema_rejects_non_positive_period(self):
        self.assertIsNone(ema([1, 2, 3], 0))


    def test_ema_rejects_bool_period(self):
        self.assertIsNone(ema([1, 2, 3], True))

    def test_rsi_rejects_float_period(self):
        self.assertIsNone(rsi([1, 2, 3], 1.5))

    def test_atr_rejects_bool_period(self):
        self.assertIsNone(atr(sample_rows(20), True))

    def test_ema_accepts_numeric_strings(self):
        self.assertAlmostEqual(ema(["1", "2", "3"], 2), 2.6666666667)

    def test_rsi_accepts_numeric_strings(self):
        self.assertEqual(rsi(["1", "2", "3"], 1), 100.0)

    def test_rsi_rejects_overflowing_price_delta(self):
        self.assertIsNone(rsi([-1e308, 1e308, 1e308], 1))

    def test_rsi_returns_none_for_non_finite_smoothed_average(self):
        self.assertIsNone(rsi([0.0, 1e308, 0.0, 1e308], 1))

    def test_rsi_is_bounded(self):
        value = rsi([float(i) for i in range(40)])
        self.assertGreaterEqual(value, 0)
        self.assertLessEqual(value, 100)

    def test_rsi_constant_series_returns_neutral(self):
        self.assertEqual(rsi([5.0] * 20, 14), 50.0)

    def test_rsi_all_gains_returns_100(self):
        self.assertEqual(rsi([float(i) for i in range(20)], 14), 100.0)

    def test_rsi_all_losses_returns_zero(self):
        self.assertEqual(rsi([float(20 - i) for i in range(20)], 14), 0.0)

    def test_analysis_rejects_non_finite_open(self):
        rows = sample_rows(60)
        rows[-1]["open"] = float("inf")
        result = analyze(rows)
        self.assertEqual(result["status"], "invalid_data")
        self.assertEqual(result["signal"], "WAIT")

    def test_atr_positive_for_valid_rows(self):
        value = atr(sample_rows())
        self.assertIsNotNone(value)
        self.assertGreater(value, 0)

    def test_atr_rejects_overflowing_true_range(self):
        rows = sample_rows(20)
        rows[0]["close"] = -1e308
        rows[1]["high"] = 1e308
        rows[1]["open"] = 1e308
        rows[1]["close"] = 1e308
        rows[1]["low"] = 1e308
        self.assertIsNone(atr(rows, 14))

    def test_atr_returns_none_when_insufficient(self):
        self.assertIsNone(atr(sample_rows(14), 14))


    def test_ema_rejects_non_finite_values(self):
        self.assertIsNone(ema([1.0, 2.0, float("nan")], 2))

    def test_rsi_rejects_non_finite_values(self):
        self.assertIsNone(rsi([1.0, 2.0, float("inf")], 1))

    def test_atr_rejects_invalid_candle_data(self):
        rows = sample_rows(20)
        rows[-1]["low"] = float("nan")
        self.assertIsNone(atr(rows, 14))


    def test_analysis_normalizes_numeric_string_ohlc(self):
        rows = sample_rows(60)
        for row in rows:
            for field in ("open", "high", "low", "close"):
                row[field] = str(row[field])
        result = analyze(rows)
        self.assertEqual(result["status"], "ok")
        self.assertIn(result["signal"], ["BUY_BIAS", "SELL_BIAS", "WAIT"])

    def test_analysis_shape_and_atr_percent(self):
        result = analyze(sample_rows())
        self.assertEqual(result["status"], "ok")
        self.assertIn(result["signal"], ["BUY_BIAS", "SELL_BIAS", "WAIT"])
        self.assertIn("indicators", result)
        self.assertIn("atr_percent_of_price", result["indicators"])
        self.assertGreater(result["indicators"]["atr_percent_of_price"], 0)
        self.assertIn(result["score_strength"], ["bullish_bias", "bearish_bias", "neutral_or_mixed"])
        self.assertIn("not a probability", result["disclaimer"])
        self.assertIn("disclaimer", result)


    def test_analysis_rejects_non_list_input(self):
        result = analyze(None)
        self.assertEqual(result["status"], "invalid_data")
        self.assertEqual(result["signal"], "WAIT")

    def test_analysis_rejects_string_input(self):
        result = analyze("not candle rows")
        self.assertEqual(result["status"], "invalid_data")
        self.assertEqual(result["score"], 0)

    def test_insufficient_data_waits(self):
        result = analyze(sample_rows(30))
        self.assertEqual(result["signal"], "WAIT")
        self.assertEqual(result["status"], "insufficient_data")

    def test_non_finite_close_is_rejected(self):
        rows = sample_rows(60)
        rows[-1]["close"] = float("nan")
        result = analyze(rows)
        self.assertEqual(result["status"], "invalid_data")
        self.assertEqual(result["signal"], "WAIT")
        self.assertEqual(result["score"], 0)

    def test_missing_ohlc_field_is_rejected(self):
        rows = sample_rows(60)
        del rows[-1]["open"]
        self.assertEqual(analyze(rows)["status"], "invalid_data")

    def test_inconsistent_candle_range_is_rejected(self):
        rows = sample_rows(60)
        rows[-1]["high"] = rows[-1]["close"] - 1
        self.assertEqual(analyze(rows)["status"], "invalid_data")

    def test_non_finite_high_is_rejected(self):
        rows = sample_rows(60)
        rows[-1]["high"] = float("inf")
        self.assertEqual(analyze(rows)["status"], "invalid_data")


class MultiTimeframeTests(unittest.TestCase):
    def make_set(self, m5, m15, h1):
        return {
            "M5": {"status": "ok", "signal": m5},
            "M15": {"status": "ok", "signal": m15},
            "H1": {"status": "ok", "signal": h1},
        }

    def test_all_timeframes_aligned_bullish(self):
        result = combine_timeframes(self.make_set("BUY_BIAS", "BUY_BIAS", "BUY_BIAS"))
        self.assertEqual(result["signal"], "BUY_BIAS")
        self.assertEqual(result["alignment"], "aligned_bullish")

    def test_m5_conflict_forces_wait(self):
        result = combine_timeframes(self.make_set("SELL_BIAS", "BUY_BIAS", "BUY_BIAS"))
        self.assertEqual(result["signal"], "WAIT")
        self.assertEqual(result["alignment"], "conflict")

    def test_higher_timeframes_disagree_forces_wait(self):
        result = combine_timeframes(self.make_set("BUY_BIAS", "BUY_BIAS", "SELL_BIAS"))
        self.assertEqual(result["signal"], "WAIT")
        self.assertEqual(result["alignment"], "higher_timeframe_conflict")

    def test_missing_timeframe_forces_wait(self):
        result = combine_timeframes({"M5": {"status": "ok", "signal": "BUY_BIAS"}})
        self.assertEqual(result["signal"], "WAIT")
        self.assertEqual(result["status"], "incomplete_data")

    def test_higher_timeframes_without_m5_confirmation_forces_wait(self):
        result = combine_timeframes(self.make_set("WAIT", "SELL_BIAS", "SELL_BIAS"))
        self.assertEqual(result["signal"], "WAIT")
        self.assertEqual(result["alignment"], "higher_timeframes_bearish")


class MarketStructureTests(unittest.TestCase):
    def test_structure_returns_wait_for_insufficient_data(self):
        result = market_structure(sample_rows(20))
        self.assertEqual(result["status"], "insufficient_data")
        self.assertEqual(result["signal"], "WAIT")

    def test_structure_rejects_invalid_ohlc(self):
        rows = sample_rows(80)
        rows[-1]["high"] = float("nan")
        result = market_structure(rows)
        self.assertEqual(result["status"], "invalid_data")

    def test_structure_output_has_heuristic_disclaimer(self):
        result = market_structure(sample_rows(100))
        self.assertEqual(result["status"], "ok")
        self.assertIn("not validated", result["method"])
        self.assertIn("No orders", result["disclaimer"])

    def test_structure_does_not_use_forming_last_candle(self):
        rows = sample_rows(100)
        rows[-1]["high"] = 1e9
        rows[-1]["low"] = 1e9
        rows[-1]["open"] = 1e9
        rows[-1]["close"] = 1e9
        result = market_structure(rows)
        self.assertNotEqual(result.get("closed_candle_time"), rows[-1].get("time"))


class ConfluenceScoreTests(unittest.TestCase):
    def bullish_inputs(self, bos="bullish", sweep="none"):
        return (
            {"status": "ok", "signal": "BUY_BIAS", "alignment": "aligned_bullish"},
            {"status": "ok", "bos": bos, "liquidity_sweep": sweep},
        )

    def test_aligned_bias_with_matching_bos_returns_buy_bias(self):
        result = confluence_score(*self.bullish_inputs())
        self.assertEqual(result["signal"], "BUY_BIAS")
        self.assertEqual(result["score"], 3)

    def test_opposed_bos_forces_wait(self):
        result = confluence_score(*self.bullish_inputs(bos="bearish"))
        self.assertEqual(result["signal"], "WAIT")
        self.assertEqual(result["score"], 0)

    def test_opposed_sweep_forces_wait(self):
        result = confluence_score(*self.bullish_inputs(sweep="buy_side"))
        self.assertEqual(result["signal"], "WAIT")

    def test_unaligned_timeframes_force_wait(self):
        multi, structure = self.bullish_inputs()
        multi["alignment"] = "conflict"
        result = confluence_score(multi, structure)
        self.assertEqual(result["signal"], "WAIT")
        self.assertEqual(result["score"], 0)

    def test_invalid_structure_fields_force_wait(self):
        multi, structure = self.bullish_inputs()
        structure["bos"] = "garbage"
        result = confluence_score(multi, structure)
        self.assertEqual(result["status"], "invalid_data")
        self.assertEqual(result["signal"], "WAIT")


if __name__ == "__main__":
    unittest.main()
