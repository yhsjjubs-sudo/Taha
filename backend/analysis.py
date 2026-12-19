"""Rule-based technical analysis module. Outputs informational signals only."""
from math import isfinite


def ema(values, period):
    if not isinstance(period, int) or isinstance(period, bool) or period <= 0:
        return None
    if not isinstance(values, (list, tuple)) or len(values) < period:
        return None
    try:
        if not all(isfinite(float(value)) for value in values):
            return None
    except (TypeError, ValueError, OverflowError):
        return None
    values = [float(value) for value in values]
    alpha = 2.0 / (period + 1.0)
    try:
        result = sum(values[:period]) / period
    except OverflowError:
        return None
    if not isfinite(result):
        return None
    for value in values[period:]:
        result = alpha * value + (1.0 - alpha) * result
        if not isfinite(result):
            return None
    return result if isfinite(result) else None


def rsi(values, period=14):
    if not isinstance(period, int) or isinstance(period, bool) or period <= 0:
        return None
    if not isinstance(values, (list, tuple)) or len(values) <= period:
        return None
    try:
        if not all(isfinite(float(value)) for value in values):
            return None
    except (TypeError, ValueError, OverflowError):
        return None
    values = [float(value) for value in values]
    gains, losses = [], []
    for i in range(1, len(values)):
        delta = values[i] - values[i - 1]
        if not isfinite(delta):
            return None
        gains.append(max(delta, 0.0))
        losses.append(max(-delta, 0.0))
    try:
        avg_gain = sum(gains[:period]) / period
        avg_loss = sum(losses[:period]) / period
    except OverflowError:
        return None
    if not isfinite(avg_gain) or not isfinite(avg_loss):
        return None
    for gain, loss in zip(gains[period:], losses[period:]):
        avg_gain = (avg_gain * (period - 1) + gain) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period
        if not isfinite(avg_gain) or not isfinite(avg_loss):
            return None
    if avg_loss == 0:
        return 100.0 if avg_gain else 50.0
    result = 100.0 - (100.0 / (1.0 + avg_gain / avg_loss))
    return result if isfinite(result) else None


def atr(rows, period=14):
    if not isinstance(period, int) or isinstance(period, bool) or period <= 0:
        return None
    if not isinstance(rows, (list, tuple)) or len(rows) <= period:
        return None
    if not _valid_ohlc(rows):
        return None
    # Convert OHLC fields before arithmetic; input feeds may encode prices as strings.
    rows = [
        {**row, "high": float(row["high"]), "low": float(row["low"]),
         "close": float(row["close"])}
        for row in rows
    ]
    trs = []
    for i in range(1, len(rows)):
        cur, prev = rows[i], rows[i - 1]
        true_range = max(
            cur["high"] - cur["low"],
            abs(cur["high"] - prev["close"]),
            abs(cur["low"] - prev["close"]),
        )
        if not isfinite(true_range):
            return None
        trs.append(true_range)
    try:
        result = sum(trs[-period:]) / period
    except OverflowError:
        return None
    return result if isfinite(result) else None


def _valid_ohlc(rows):
    """Reject missing, non-finite, or internally inconsistent OHLC values."""
    try:
        for row in rows:
            op, high, low, close = (
                float(row["open"]), float(row["high"]),
                float(row["low"]), float(row["close"]),
            )
            if not all(isfinite(value) for value in (op, high, low, close)):
                return False
            if high < max(op, close) or low > min(op, close) or high < low:
                return False
    except (KeyError, TypeError, ValueError, OverflowError):
        return False
    return True


def _score_strength(score):
    """Return a descriptive label for the small rule score, not probability."""
    if score >= 2:
        return "bullish_bias"
    if score <= -2:
        return "bearish_bias"
    return "neutral_or_mixed"


def analyze(rows):
    """Rows must be chronological dicts with valid open/high/low/close."""
    if not isinstance(rows, (list, tuple)):
        return {"status": "invalid_data", "signal": "WAIT", "score": 0}
    if len(rows) < 60:
        return {
            "status": "insufficient_data",
            "signal": "WAIT",
            "score": 0,
            "message": "At least 60 candles are required.",
        }
    if not _valid_ohlc(rows):
        return {"status": "invalid_data", "signal": "WAIT", "score": 0}

    # Normalize candle values once so numeric strings do not break comparisons.
    rows = [
        {**row, "open": float(row["open"]), "high": float(row["high"]),
         "low": float(row["low"]), "close": float(row["close"])}
        for row in rows
    ]
    closes = [row["close"] for row in rows]
    e20, e50 = ema(closes, 20), ema(closes, 50)
    r = rsi(closes, 14)
    volatility = atr(rows, 14)
    latest_close = closes[-1]
    volatility_percent = None
    if volatility is not None and latest_close > 0:
        candidate_percent = volatility / latest_close * 100.0
        if isfinite(candidate_percent):
            volatility_percent = candidate_percent

    score = 0
    reasons = []
    if e20 is not None and e50 is not None:
        if e20 > e50:
            score += 1
            reasons.append("EMA20 above EMA50")
        elif e20 < e50:
            score -= 1
            reasons.append("EMA20 below EMA50")

    if r is not None:
        if 50 < r < 70:
            score += 1
            reasons.append("RSI supports bullish momentum")
        elif 30 < r < 50:
            score -= 1
            reasons.append("RSI supports bearish momentum")
        elif r >= 70:
            reasons.append("RSI elevated; bullish entry caution")
        elif r <= 30:
            reasons.append("RSI low; bearish entry caution")

    recent = rows[-1]
    if recent["close"] > rows[-2]["high"]:
        score += 1
        reasons.append("Close broke previous candle high")
    elif recent["close"] < rows[-2]["low"]:
        score -= 1
        reasons.append("Close broke previous candle low")

    if score >= 2:
        signal = "BUY_BIAS"
    elif score <= -2:
        signal = "SELL_BIAS"
    else:
        signal = "WAIT"

    return {
        "status": "ok",
        "signal": signal,
        "score": score,
        "score_strength": _score_strength(score),
        "indicators": {
            "ema20": round(e20, 5) if e20 is not None else None,
            "ema50": round(e50, 5) if e50 is not None else None,
            "rsi14": round(r, 2) if r is not None else None,
            "atr14": round(volatility, 5) if volatility is not None else None,
            "atr_percent_of_price": round(volatility_percent, 4) if volatility_percent is not None else None,
        },
        "reasons": reasons,
        "candle_time": recent.get("time"),
        "disclaimer": (
            "Rule-based informational bias only; score_strength is a descriptive label, not a probability or confidence estimate. "
            "ATR percentage is descriptive volatility context, not a stop-loss or position-size recommendation. "
            "Not a validated trading system. No orders are placed."
        ),
    }



def combine_timeframes(analyses):
    """Combine M5/M15/H1 informational biases; never treat agreement as probability."""
    required = ("M5", "M15", "H1")
    if not isinstance(analyses, dict) or any(
        key not in analyses or not isinstance(analyses[key], dict)
        or analyses[key].get("status") != "ok"
        for key in required
    ):
        return {
            "status": "incomplete_data",
            "signal": "WAIT",
            "alignment": "unavailable",
            "reason": "Valid analysis is required for M5, M15, and H1.",
        }

    signals = {key: analyses[key].get("signal") for key in required}
    allowed = {"BUY_BIAS", "SELL_BIAS", "WAIT"}
    if any(value not in allowed for value in signals.values()):
        return {
            "status": "invalid_data",
            "signal": "WAIT",
            "alignment": "unavailable",
            "reason": "One or more timeframe signals are invalid.",
        }

    higher = (signals["M15"], signals["H1"])
    if higher == ("BUY_BIAS", "BUY_BIAS"):
        if signals["M5"] == "BUY_BIAS":
            alignment, signal = "aligned_bullish", "BUY_BIAS"
            reason = "All three timeframes show bullish bias."
        elif signals["M5"] == "SELL_BIAS":
            alignment, signal = "conflict", "WAIT"
            reason = "M5 conflicts with bullish M15 and H1 biases."
        else:
            alignment, signal = "higher_timeframes_bullish", "WAIT"
            reason = "Higher timeframes are bullish; M5 has no confirmation."
    elif higher == ("SELL_BIAS", "SELL_BIAS"):
        if signals["M5"] == "SELL_BIAS":
            alignment, signal = "aligned_bearish", "SELL_BIAS"
            reason = "All three timeframes show bearish bias."
        elif signals["M5"] == "BUY_BIAS":
            alignment, signal = "conflict", "WAIT"
            reason = "M5 conflicts with bearish M15 and H1 biases."
        else:
            alignment, signal = "higher_timeframes_bearish", "WAIT"
            reason = "Higher timeframes are bearish; M5 has no confirmation."
    elif "BUY_BIAS" in higher and "SELL_BIAS" in higher:
        alignment, signal = "higher_timeframe_conflict", "WAIT"
        reason = "M15 and H1 disagree."
    else:
        alignment, signal = "mixed", "WAIT"
        reason = "Higher-timeframe agreement is insufficient."

    return {
        "status": "ok",
        "signal": signal,
        "alignment": alignment,
        "timeframe_signals": signals,
        "reason": reason,
        "disclaimer": (
            "Informational multi-timeframe agreement only; not a probability, "
            "validated entry, or trading recommendation. No orders are placed."
        ),
    }


def market_structure(rows, swing_window=3, lookback=100):
    """Describe recent swing breaks and liquidity sweeps from closed candles."""
    if not isinstance(rows, (list, tuple)) or len(rows) < max(60, swing_window * 2 + 5):
        return {"status": "insufficient_data", "signal": "WAIT", "bos": "none", "sweep": "none"}
    if not isinstance(swing_window, int) or isinstance(swing_window, bool) or swing_window < 1:
        return {"status": "invalid_parameters", "signal": "WAIT", "bos": "none", "sweep": "none"}
    if not _valid_ohlc(rows):
        return {"status": "invalid_data", "signal": "WAIT", "bos": "none", "sweep": "none"}

    normalized = [
        {**row, "open": float(row["open"]), "high": float(row["high"]),
         "low": float(row["low"]), "close": float(row["close"])}
        for row in rows
    ]
    # MT5's newest candle may still be forming. Use only fully closed bars.
    closed = normalized[:-1]
    closed = closed[-max(lookback, swing_window * 2 + 5):]
    if len(closed) < swing_window * 2 + 5:
        return {"status": "insufficient_data", "signal": "WAIT", "bos": "none", "sweep": "none"}

    highs, lows = [], []
    for index in range(swing_window, len(closed) - swing_window):
        window = closed[index - swing_window:index + swing_window + 1]
        high = closed[index]["high"]
        low = closed[index]["low"]
        if high == max(item["high"] for item in window) and sum(item["high"] == high for item in window) == 1:
            highs.append((index, high))
        if low == min(item["low"] for item in window) and sum(item["low"] == low for item in window) == 1:
            lows.append((index, low))

    last = closed[-1]
    # Swing levels must predate the most recent closed candle.
    prior_highs = [(idx, value) for idx, value in highs if idx < len(closed) - 1]
    prior_lows = [(idx, value) for idx, value in lows if idx < len(closed) - 1]
    recent_high = prior_highs[-1] if prior_highs else None
    recent_low = prior_lows[-1] if prior_lows else None

    bos = "none"
    sweep = "none"
    if recent_high and last["close"] > recent_high[1]:
        bos = "bullish"
    elif recent_low and last["close"] < recent_low[1]:
        bos = "bearish"

    if recent_high and last["high"] > recent_high[1] and last["close"] < recent_high[1]:
        sweep = "buy_side"
    elif recent_low and last["low"] < recent_low[1] and last["close"] > recent_low[1]:
        sweep = "sell_side"

    signal = "WAIT"
    if bos == "bullish" and sweep != "buy_side":
        signal = "BUY_BIAS"
    elif bos == "bearish" and sweep != "sell_side":
        signal = "SELL_BIAS"

    return {
        "status": "ok",
        "signal": signal,
        "bos": bos,
        "liquidity_sweep": sweep,
        "swing_high": recent_high[1] if recent_high else None,
        "swing_low": recent_low[1] if recent_low else None,
        "closed_candle_time": last.get("time"),
        "method": "swing-window structure heuristic; descriptive, not validated",
        "disclaimer": "BOS and liquidity sweep labels are heuristic market descriptions, not validated signals or probabilities. No orders are placed.",
    }


def confluence_score(multi_analysis, structure_analysis):
    """Conservative confluence tally; descriptive only, never a probability."""
    if not isinstance(multi_analysis, dict) or multi_analysis.get("status") != "ok":
        return {"status": "incomplete_data", "signal": "WAIT", "score": 0, "reason": "Multi-timeframe analysis unavailable."}
    if not isinstance(structure_analysis, dict) or structure_analysis.get("status") != "ok":
        return {"status": "incomplete_data", "signal": "WAIT", "score": 0, "reason": "Market structure analysis unavailable."}
    alignment = multi_analysis.get("alignment")
    base_signal = multi_analysis.get("signal")
    bos = structure_analysis.get("bos")
    sweep = structure_analysis.get("liquidity_sweep")
    if alignment not in {"aligned_bullish", "aligned_bearish"} or base_signal not in {"BUY_BIAS", "SELL_BIAS"}:
        return {"status": "ok", "signal": "WAIT", "score": 0, "reason": "Timeframes are not fully aligned."}
    if bos not in {"bullish", "bearish", "none"} or sweep not in {"buy_side", "sell_side", "none"}:
        return {"status": "invalid_data", "signal": "WAIT", "score": 0, "reason": "Invalid structure fields."}
    direction = 1 if base_signal == "BUY_BIAS" else -1
    aligned_bos = (bos == "bullish" and direction == 1) or (bos == "bearish" and direction == -1)
    opposed_bos = (bos == "bullish" and direction == -1) or (bos == "bearish" and direction == 1)
    opposed_sweep = (sweep == "buy_side" and direction == 1) or (sweep == "sell_side" and direction == -1)
    reasons = ["M5/M15/H1 aligned"]
    score = 2
    if aligned_bos:
        score += 1
        reasons.append("BOS agrees with the aligned bias")
    if opposed_bos or opposed_sweep:
        return {
            "status": "ok", "signal": "WAIT", "score": 0,
            "reason": "Structure conflicts with bias; conservative hold.",
            "alignment": alignment, "bos": bos, "liquidity_sweep": sweep,
            "reasons": reasons + ["Conflict filter activated"],
            "disclaimer": "Descriptive heuristic score, not probability or validated trade advice. No orders placed.",
        }
    return {
        "status": "ok", "signal": base_signal if score >= 3 else "WAIT", "score": score,
        "alignment": alignment, "bos": bos, "liquidity_sweep": sweep,
        "reasons": reasons, "reason": "Bias agreement with structure filter; research-only.",
        "disclaimer": "Descriptive heuristic score, not probability or validated trade advice. No orders placed.",
    }
