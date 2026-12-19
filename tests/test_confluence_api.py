import unittest
from unittest.mock import patch

from backend import main


def generated_rates(count=80):
    rows = []
    price = 2000.0
    for index in range(count):
        op = price
        close = price + 0.25
        rows.append({"time": 1767225600 + index * 300, "open": op,
                     "high": close + 0.1, "low": op - 0.1, "close": close})
        price = close
    return rows


class ConfluenceAPITests(unittest.TestCase):
    @patch.object(main.mt5, "shutdown")
    @patch.object(main.mt5, "copy_rates_from_pos", side_effect=[generated_rates(), generated_rates(), generated_rates()])
    @patch.object(main.mt5, "symbol_select", return_value=True)
    @patch.object(main, "connect_terminal")
    def test_endpoint_returns_combined_research_result(
        self, connect, symbol_select, copy_rates, shutdown
    ):
        result = main.confluence()
        self.assertEqual(set(result["timeframes"]), {"M5", "M15", "H1"})
        self.assertIn("structure", result)
        self.assertIn("confluence", result)
        self.assertEqual(copy_rates.call_count, 3)
        connect.assert_called_once_with()
        shutdown.assert_called_once_with()

    @patch.object(main.mt5, "shutdown")
    @patch.object(main.mt5, "copy_rates_from_pos", side_effect=[generated_rates(), [], generated_rates()])
    @patch.object(main.mt5, "symbol_select", return_value=True)
    @patch.object(main, "connect_terminal")
    def test_insufficient_data_raises_503_and_cleans_session(
        self, connect, symbol_select, copy_rates, shutdown
    ):
        with self.assertRaises(main.HTTPException) as raised:
            main.confluence()
        self.assertEqual(raised.exception.status_code, 503)
        shutdown.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
