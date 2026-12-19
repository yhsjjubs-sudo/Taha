import unittest
from unittest.mock import patch

from backend import main


def make_rates(count=80):
    rows = []
    price = 2000.0
    for index in range(count):
        open_price = price
        close = price + 0.25
        rows.append({
            "time": 1767225600 + index * 300,
            "open": open_price,
            "high": close + 0.1,
            "low": open_price - 0.1,
            "close": close,
        })
        price = close
    return rows


class StructureAPITests(unittest.TestCase):
    @patch.object(main.mt5, "shutdown")
    @patch.object(main.mt5, "copy_rates_from_pos", return_value=make_rates())
    @patch.object(main.mt5, "symbol_select", return_value=True)
    @patch.object(main, "connect_terminal")
    def test_structure_endpoint_returns_closed_bar_analysis(
        self, connect, symbol_select, copy_rates, shutdown
    ):
        result = main.structure(symbol="XAUUSD", timeframe="M5", count=300)

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["timeframe"], "M5")
        self.assertIn("bos", result)
        self.assertIn("liquidity_sweep", result)
        self.assertEqual(result["signal"], "WAIT")
        connect.assert_called_once_with()
        symbol_select.assert_called_once_with("XAUUSD", True)
        copy_rates.assert_called_once()
        shutdown.assert_called_once_with()

    @patch.object(main.mt5, "shutdown")
    @patch.object(main.mt5, "copy_rates_from_pos", return_value=[])
    @patch.object(main.mt5, "symbol_select", return_value=True)
    @patch.object(main, "connect_terminal")
    def test_structure_endpoint_handles_missing_rates(
        self, connect, symbol_select, copy_rates, shutdown
    ):
        with self.assertRaises(main.HTTPException) as raised:
            main.structure(symbol="XAUUSD", timeframe="M5", count=300)

        self.assertEqual(raised.exception.status_code, 503)
        shutdown.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
