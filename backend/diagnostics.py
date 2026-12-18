"""Read-only helpers for describing quote and candle data freshness."""
from datetime import datetime, timezone
from math import isfinite


def parse_utc(value):
    """Parse an ISO timestamp into aware UTC datetime; return None if invalid."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, OverflowError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def freshness_label(age_seconds):
    """Label data freshness in plain language; thresholds are informational."""
    if age_seconds is None:
        return "unknown"
    try:
        age = float(age_seconds)
    except (TypeError, ValueError, OverflowError):
        return "unknown"
    if not isfinite(age):
        return "unknown"
    if age < 0:
        return "clock_mismatch"
    if age <= 30:
        return "fresh"
    if age <= 180:
        return "delayed"
    return "stale"


def candle_freshness(candle_time, now=None, timeframe_seconds=300):
    """Return timestamp age and descriptive label; does not drive trade logic."""
    parsed = parse_utc(candle_time)
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    if parsed is None:
        return {"age_seconds": None, "label": "unknown"}
    try:
        timeframe = max(0, int(timeframe_seconds))
        age = (current.astimezone(timezone.utc) - parsed).total_seconds()
    except (TypeError, ValueError, OverflowError):
        return {"age_seconds": None, "label": "unknown"}
    # Candles are timestamped at their open; allow the nominal timeframe window.
    effective_age = max(0.0, age - timeframe)
    return {"age_seconds": round(age, 2), "label": freshness_label(effective_age)}
