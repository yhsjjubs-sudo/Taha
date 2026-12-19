"""Unit tests for the read-only API smoke check."""
import json
from unittest.mock import patch

from tools.arvan_smoke_check import check_health


class FakeResponse:
    status = 200

    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.body


def test_health_json_object_passes():
    response = FakeResponse(json.dumps({"connected": True}).encode())
    with patch("urllib.request.urlopen", return_value=response):
        ok, detail = check_health("http://localhost:8000")
    assert ok
    assert "HTTP 200" in detail


def test_non_object_json_fails():
    response = FakeResponse(json.dumps(["not", "an", "object"]).encode())
    with patch("urllib.request.urlopen", return_value=response):
        ok, detail = check_health("http://localhost:8000")
    assert not ok
    assert "object" in detail


def test_invalid_json_fails():
    response = FakeResponse(b"not-json")
    with patch("urllib.request.urlopen", return_value=response):
        ok, detail = check_health("http://localhost:8000")
    assert not ok
    assert "JSON" in detail
