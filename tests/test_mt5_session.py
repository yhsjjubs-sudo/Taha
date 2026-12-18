import unittest
from types import SimpleNamespace
from unittest.mock import patch

from backend import main


class MT5SessionTests(unittest.TestCase):
    @patch.object(main.mt5, "shutdown")
    @patch.object(main.mt5, "account_info", return_value=object())
    @patch.object(main.mt5, "terminal_info", return_value=SimpleNamespace(connected=True, name="Test terminal"))
    @patch.object(main.mt5, "initialize", return_value=True)
    def test_health_closes_session_after_success(
        self, initialize, terminal_info, account_info, shutdown
    ):
        result = main.health()

        self.assertTrue(result["connected"])
        self.assertTrue(result["account_logged_in"])
        initialize.assert_called_once_with()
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
            main.latest()

        self.assertEqual(raised.exception.status_code, 503)
        shutdown.assert_not_called()


if __name__ == "__main__":
    unittest.main()
