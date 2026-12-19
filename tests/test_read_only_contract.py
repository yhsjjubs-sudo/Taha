"""Security regression checks for the MT5 bridge's read-only contract."""
import unittest

from fastapi.testclient import TestClient
from backend.main import app


class ReadOnlyContractTests(unittest.TestCase):
    def test_application_exposes_no_mutating_http_methods(self):
        allowed_methods = {"GET", "HEAD"}
        for route in app.routes:
            methods = getattr(route, "methods", None) or set()
            self.assertTrue(
                methods.issubset(allowed_methods),
                f"Mutating HTTP method found on route {route.path}: {methods}",
            )

    def test_no_order_execution_routes_are_registered(self):
        forbidden_terms = ("order", "trade", "position", "execute")
        for route in app.routes:
            path = getattr(route, "path", "").lower()
            self.assertFalse(
                any(term in path for term in forbidden_terms),
                f"Potential order-execution route found: {path}",
            )

    def test_root_explicitly_reports_orders_disabled(self):
        response = TestClient(app).get("/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["orders_enabled"])
        self.assertEqual(response.json()["mode"], "read-only")


if __name__ == "__main__":
    unittest.main()
