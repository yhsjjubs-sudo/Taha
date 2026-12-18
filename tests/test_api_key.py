import unittest

from backend.main import api_key_matches


class ApiKeyTests(unittest.TestCase):
    def test_accepts_exact_configured_key(self):
        self.assertTrue(api_key_matches("demo-secret", "demo-secret"))

    def test_rejects_wrong_key(self):
        self.assertFalse(api_key_matches("wrong", "demo-secret"))

    def test_rejects_missing_key(self):
        self.assertFalse(api_key_matches("", "demo-secret"))
        self.assertFalse(api_key_matches(None, "demo-secret"))

    def test_rejects_unconfigured_key(self):
        self.assertFalse(api_key_matches("demo-secret", ""))


if __name__ == "__main__":
    unittest.main()
