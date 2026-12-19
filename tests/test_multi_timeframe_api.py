import unittest
from unittest.mock import patch

from backend import main


def rates(count=80):
    result = []
    price = 2000.0
    for index in range(count):
        open_price = price
        close = price + 0.25
        result.append({
            "time": 1767225600 + index * 300,
            "open": open_price,
            "high": close + 0.1,
            "low": open_price - 0.1,
            "close": close,
        })
        price = close
    return result


class MultiTimeframeAPITests(unittest.TestCase):
    @patch.object(main.mt5, "shutdown")
    @patch.object(main.mt5, "copy_rates_from_pos", side_effect=[rates(), rates(), rates()])
    @patch.object(main.mt5, "symbol_select", return_value=True)
    @patch.object(main, "connect_terminal")
    def test_multi_analysis_reads_all_timeframes_and_closes_session(
        self, connect, symbol_select, copy_rates, shutdown
    ):
        result = main.multi_analysis(symbol="XAUUSD", count=300)

        self.assertEqual(set(result["timeframes"]), {"M5", "M15", "H1"})
        self.assertEqual(copy_rates.call_count, 3)
        self.assertEqual(result["combined"]["signal"], "BUY_BIAS")
        connect.assert_called_once_with()
        symbol_select.assert_called_once_with("XAUUSD", True)
        shutdown.assert_called_once_with()

    @patch.object(main.mt5, "shutdown")
    @patch.object(main.mt5, "copy_rates_from_pos", side_effect=[rates(), [], rates()])
    @patch.object(main.mt5, "symbol_select", return_value=True)
    @patch.object(main, "connect_terminal")
    def test_missing_timeframe_data_returns_503_and_closes_session(
        self, connect, symbol_select, copy_rates, shutdown
    ):
        with self.assertRaises(main.HTTPException) as raised:
            main.multi_analysis()

        self.assertEqual(raised.exception.status_code, 503)
        shutdown.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
