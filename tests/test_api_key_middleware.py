"""Regression tests for the optional API-key HTTP middleware."""
import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from backend.main import app


class ApiKeyMiddlewareTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_key_is_required_when_configured(self):
        with patch.dict(os.environ, {"ARVAN_API_KEY": "test-secret"}):
            response = self.client.get("/")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["detail"], "API key required or invalid")

    def test_correct_key_allows_request(self):
        with patch.dict(os.environ, {"ARVAN_API_KEY": "test-secret"}):
            response = self.client.get("/", headers={"X-API-Key": "test-secret"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["orders_enabled"])

    def test_wrong_key_is_rejected(self):
        with patch.dict(os.environ, {"ARVAN_API_KEY": "test-secret"}):
            response = self.client.get("/", headers={"X-API-Key": "wrong"})
        self.assertEqual(response.status_code, 401)

    def test_key_check_is_disabled_when_unconfigured(self):
        with patch.dict(os.environ, {"ARVAN_API_KEY": ""}):
            response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_cors_preflight_does_not_require_api_key(self):
        with patch.dict(os.environ, {"ARVAN_API_KEY": "test-secret"}):
            response = self.client.options(
                "/",
                headers={
                    "Origin": "http://localhost:8000",
                    "Access-Control-Request-Method": "GET",
                },
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("access-control-allow-origin"), "http://localhost:8000")


if __name__ == "__main__":
    unittest.main()
