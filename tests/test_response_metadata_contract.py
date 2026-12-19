"""Contract tests for shared bridge response metadata."""
import unittest
from datetime import datetime, timezone

from backend.main import response_meta


class ResponseMetadataContractTests(unittest.TestCase):
    def test_orders_are_always_disabled(self):
        metadata = response_meta()
        self.assertIn("orders_enabled", metadata)
        self.assertIs(metadata["orders_enabled"], False)

    def test_server_time_is_parseable_utc_iso_timestamp(self):
        metadata = response_meta()
        self.assertIn("server_time", metadata)
        timestamp = datetime.fromisoformat(metadata["server_time"])
        self.assertIsNotNone(timestamp.tzinfo)
        self.assertEqual(timestamp.utcoffset(), timezone.utc.utcoffset(timestamp))


if __name__ == "__main__":
    unittest.main()
