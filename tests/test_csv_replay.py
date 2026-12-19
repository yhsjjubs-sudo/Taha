import unittest

from tools.arvan_csv_replay import replay


def candle(time, open_, close):
    return {"time": time, "open": open_, "high": max(open_, close),
            "low": min(open_, close), "close": close}


class ReplayTests(unittest.TestCase):
    def test_next_bar_entry_and_exit_with_cost(self):
        candles = [
            candle("t0", 10, 10),
            candle("t1", 10, 12),  # signal UP at close
            candle("t2", 12, 14),  # entry at open 12, exit close 14
            candle("t3", 14, 15),
        ]
        result = replay(candles, horizon=1, cost_per_round_trip=0.5)
        first = result["results"][0]
        self.assertEqual(first["direction"], "UP")
        self.assertEqual(first["gross_points"], 2.0)
        self.assertEqual(first["net_points"], 1.5)
        self.assertTrue(first["win"])

    def test_no_future_result_is_included(self):
        candles = [candle("t0", 1, 1), candle("t1", 1, 2), candle("t2", 2, 3)]
        result = replay(candles, horizon=1)
        self.assertEqual(result["observations"], 1)
        self.assertEqual(result["results"][0]["exit_time"], "t2")

    def test_invalid_parameters_rejected(self):
        candles = [candle("t0", 1, 1), candle("t1", 1, 2), candle("t2", 2, 3)]
        with self.assertRaises(ValueError):
            replay(candles, horizon=0)
        with self.assertRaises(ValueError):
            replay(candles, cost_per_round_trip=-1)


if __name__ == "__main__":
    unittest.main()
