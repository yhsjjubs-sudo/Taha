"""Contract tests for the read-only bridge health summary."""
import unittest

from backend.health_summary import summarize_bridge_health


class BridgeHealthSummaryTests(unittest.TestCase):
    def test_healthy_terminal_requires_connection_login_and_fresh_tick(self):
        result = summarize_bridge_health({
            "connected": True,
            "account_logged_in": True,
            "tick_age_seconds": 12.5,
        })
        self.assertEqual(result["status"], "healthy")
        self.assertTrue(result["tick_fresh"])
        self.assertFalse(result["warnings"])
        self.assertIs(result["orders_enabled"], False)

    def test_disconnected_terminal_is_degraded(self):
        result = summarize_bridge_health({
            "connected": False,
            "account_logged_in": True,
            "tick_age_seconds": 1,
        })
        self.assertEqual(result["status"], "degraded")
        self.assertIn("MT5 terminal is not connected", result["warnings"])

    def test_missing_account_and_tick_are_reported(self):
        result = summarize_bridge_health({
            "connected": True,
            "account_logged_in": False,
            "tick_age_seconds": None,
        })
        self.assertEqual(result["status"], "degraded")
        self.assertIn("No logged-in MT5 account detected", result["warnings"])
        self.assertIn("Tick age is unavailable", result["warnings"])

    def test_stale_tick_is_reported(self):
        result = summarize_bridge_health({
            "connected": True,
            "account_logged_in": True,
            "tick_age_seconds": 31,
        })
        self.assertFalse(result["tick_fresh"])
        self.assertIn("Tick is stale (31s; limit 30s)", result["warnings"])

    def test_boolean_tick_age_is_rejected(self):
        result = summarize_bridge_health({
            "connected": True,
            "account_logged_in": True,
            "tick_age_seconds": True,
        })
        self.assertFalse(result["tick_fresh"])
        self.assertIn("Tick age is invalid", result["warnings"])

    def test_non_positive_freshness_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            summarize_bridge_health(
                {"connected": True, "account_logged_in": True, "tick_age_seconds": 1},
                max_tick_age_seconds=0,
            )


if __name__ == "__main__":
    unittest.main()
