import unittest
from types import SimpleNamespace
from unittest.mock import patch

from backend import main


class MT5SessionTests(unittest.TestCase):
    def test_health_closes_session_after_success(self):
        with patch.object(main.mt5, "shutdown") as shutdown, \
             patch.object(main.mt5, "account_info", return_value=object()), \
             patch.object(main.mt5, "terminal_info", return_value=SimpleNamespace(connected=True, name="Test terminal")), \
             patch.object(main.mt5, "symbol_select", return_value=True) as symbol_select, \
             patch.object(main.mt5, "symbol_info_tick", return_value=SimpleNamespace(time=1767225600, bid=2000.0, ask=2000.2)), \
             patch.object(main, "tick_age_seconds", return_value=4.0), \
             patch.object(main.mt5, "initialize", return_value=True) as initialize:
            result = main.health(symbol="XAUUSD")

        self.assertTrue(result["connected"])
        self.assertTrue(result["account_logged_in"])
        self.assertEqual(result["tick_age_seconds"], 4.0)
        self.assertEqual(result["diagnostics"]["status"], "healthy")
        self.assertFalse(result["orders_enabled"])
        initialize.assert_called_once_with()
        symbol_select.assert_called_once_with("XAUUSD", True)
        shutdown.assert_called_once_with()

    @patch.object(main.mt5, "shutdown")
    @patch.object(main.mt5, "terminal_info", side_effect=RuntimeError("terminal failure"))
    @patch.object(main.mt5, "initialize", return_value=True)
    def test_health_closes_session_after_exception(
        self, initialize, terminal_info, shutdown
    ):
        with self.assertRaisesRegex(RuntimeError, "terminal failure"):
            main.health()

        initialize.assert_called_once_with()
        shutdown.assert_called_once_with()

    @patch.object(main.mt5, "shutdown")
    @patch.object(main.mt5, "initialize", return_value=False)
    @patch.object(main.mt5, "last_error", return_value=(-1, "not available"))
    def test_failed_initialization_does_not_run_endpoint(
        self, last_error, initialize, shutdown
    ):
        with self.assertRaises(main.HTTPException) as raised:
            main.latest(symbol="XAUUSD")

        self.assertEqual(raised.exception.status_code, 503)
        shutdown.assert_not_called()

    @patch.object(main.mt5, "shutdown")
    @patch.object(main.mt5, "symbol_info_tick", return_value=SimpleNamespace(time=1767225600, bid=2000.0, ask=2000.2))
    @patch.object(main.mt5, "symbol_select", return_value=True)
    @patch.object(main.mt5, "initialize", return_value=True)
    def test_latest_initializes_exactly_once_and_closes(
        self, initialize, symbol_select, symbol_info_tick, shutdown
    ):
        result = main.latest(symbol="XAUUSD")

        self.assertEqual(result["symbol"], "XAUUSD")
        self.assertEqual(result["bid"], 2000.0)
        initialize.assert_called_once_with()
        symbol_select.assert_called_once_with("XAUUSD", True)
        symbol_info_tick.assert_called_once_with("XAUUSD")
        shutdown.assert_called_once_with()

    @patch.object(main.mt5, "shutdown")
    @patch.object(main, "connect_terminal")
    def test_terminal_lock_is_held_during_endpoint(self, connect, shutdown):
        observed = []

        @main.terminal_session
        def sample_endpoint():
            observed.append(main.MT5_LOCK.locked())
            return "ok"

        self.assertEqual(sample_endpoint(), "ok")
        self.assertEqual(observed, [True])
        self.assertFalse(main.MT5_LOCK.locked())
        connect.assert_called_once_with()
        shutdown.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
