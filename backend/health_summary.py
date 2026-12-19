"""Read-only MT5 bridge diagnostic summary.

The module is intentionally pure: it accepts already-collected health/tick
fields and does not connect to MT5 or perform trading actions.
"""
from __future__ import annotations

from typing import Any


def summarize_bridge_health(payload: dict[str, Any], max_tick_age_seconds: float = 30.0) -> dict[str, Any]:
    """Normalize bridge health information into status and actionable warnings."""
    if max_tick_age_seconds <= 0:
        raise ValueError("max_tick_age_seconds must be positive")

    warnings: list[str] = []
    connected = payload.get("connected") is True
    logged_in = payload.get("account_logged_in") is True
    if not connected:
        warnings.append("MT5 terminal is not connected")
    if not logged_in:
        warnings.append("No logged-in MT5 account detected")

    age = payload.get("tick_age_seconds")
    tick_fresh = isinstance(age, (int, float)) and not isinstance(age, bool) and age >= 0 and age <= max_tick_age_seconds
    if age is None:
        warnings.append("Tick age is unavailable")
    elif not isinstance(age, (int, float)) or isinstance(age, bool) or age < 0:
        warnings.append("Tick age is invalid")
    elif age > max_tick_age_seconds:
        warnings.append(f"Tick is stale ({age:g}s; limit {max_tick_age_seconds:g}s)")

    healthy = connected and logged_in and tick_fresh
    return {
        "status": "healthy" if healthy else "degraded",
        "connected": connected,
        "account_logged_in": logged_in,
        "tick_fresh": tick_fresh,
        "warnings": warnings,
        "orders_enabled": False,
    }
