"""Tests for pure bridge health diagnostic summary."""
import pytest

from backend.health_summary import summarize_bridge_health


def test_all_healthy_fields_return_healthy():
    result = summarize_bridge_health({
        "connected": True,
        "account_logged_in": True,
        "tick_age_seconds": 4.5,
    })
    assert result["status"] == "healthy"
    assert result["warnings"] == []
    assert result["orders_enabled"] is False


def test_disconnected_terminal_is_degraded():
    result = summarize_bridge_health({
        "connected": False,
        "account_logged_in": True,
        "tick_age_seconds": 2,
    })
    assert result["status"] == "degraded"
    assert "MT5 terminal is not connected" in result["warnings"]


def test_stale_tick_is_degraded():
    result = summarize_bridge_health({
        "connected": True,
        "account_logged_in": True,
        "tick_age_seconds": 45,
    })
    assert result["status"] == "degraded"
    assert result["tick_fresh"] is False


def test_missing_tick_is_degraded():
    result = summarize_bridge_health({
        "connected": True,
        "account_logged_in": True,
    })
    assert result["status"] == "degraded"
    assert "Tick age is unavailable" in result["warnings"]


def test_invalid_threshold_raises():
    with pytest.raises(ValueError):
        summarize_bridge_health({}, max_tick_age_seconds=0)
