"""Read-only helpers for describing quote and candle data freshness."""
from datetime import datetime, timezone


def parse_utc(value):
    """Parse an ISO timestamp into aware UTC datetime; return None if invalid."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def freshness_label(age_seconds):
    """Label data freshness in plain language; thresholds are informational."""
    if age_seconds is None:
        return "unknown"
    if age_seconds < 0:
        return "clock_mismatch"
    if age_seconds <= 30:
        return "fresh"
    if age_seconds <= 180:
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
    age = (current.astimezone(timezone.utc) - parsed).total_seconds()
    # Candles are timestamped at their open; allow the nominal timeframe window.
    effective_age = max(0.0, age - max(0, timeframe_seconds))
    return {"age_seconds": round(age, 2), "label": freshness_label(effective_age)}
