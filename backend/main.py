"""ARVAN AI MT5 read-only bridge. No trade/order endpoints are implemented."""
from datetime import datetime, timezone
from functools import wraps
import os
import secrets
import time
from threading import Lock

import MetaTrader5 as mt5
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from backend.analysis import analyze, combine_timeframes, market_structure, confluence_score
from backend.health_summary import summarize_bridge_health
from backend.diagnostics import freshness_label

app = FastAPI(title="ARVAN AI MT5 Bridge", version="0.1.3")

def api_key_matches(provided, expected):
    """Compare configured API credentials without leaking timing information."""
    return bool(provided and expected) and secrets.compare_digest(str(provided).encode("utf-8"), str(expected).encode("utf-8"))


@app.middleware("http")
async def api_key_guard(request: Request, call_next):
    """Require an API key when ARVAN_API_KEY is configured; allow CORS preflight."""
    if request.method == "OPTIONS":
        return await call_next(request)
    expected = os.getenv("ARVAN_API_KEY", "").strip()
    if expected and not api_key_matches(request.headers.get("X-API-Key", ""), expected):
        return JSONResponse(status_code=401, content={"detail": "API key required or invalid"})
    return await call_next(request)


origins = [
    x.strip()
    for x in os.getenv(
        "ARVAN_ALLOWED_ORIGINS",
        "http://localhost:8000,http://127.0.0.1:8000",
    ).split(",")
    if x.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)

TIMEFRAMES = {"M5": mt5.TIMEFRAME_M5, "M15": mt5.TIMEFRAME_M15, "H1": mt5.TIMEFRAME_H1}

# MT5 uses one terminal connection per process; serialize API sessions.
MT5_LOCK = Lock()


def connect_terminal():
    if not mt5.initialize():
        raise HTTPException(status_code=503, detail=f"MT5 initialize failed: {mt5.last_error()}")


def terminal_session(endpoint):
    """Ensure every initialized MT5 session is closed, including on exceptions."""
    @wraps(endpoint)
    def wrapped(*args, **kwargs):
        with MT5_LOCK:
            connect_terminal()
            try:
                return endpoint(*args, **kwargs)
            finally:
                mt5.shutdown()
    return wrapped


def response_meta():
    return {"server_time": datetime.now(timezone.utc).isoformat(), "orders_enabled": False}


def tick_age_seconds(tick_time):
    """Age of tick against UTC wall clock; negative values are clamped to zero."""
    return max(0.0, time.time() - float(tick_time))


@app.get("/")
def root():
    return {"name": "ARVAN AI MT5 Bridge", "mode": "read-only", **response_meta()}


@app.get("/health")
@terminal_session
def health(symbol: str = Query("XAUUSD", min_length=1, max_length=32)):
    """Report terminal/account status and live tick freshness without trading."""
    info = mt5.terminal_info()
    account = mt5.account_info()
    connected = info is not None and bool(info.connected)
    logged_in = account is not None

    tick_age = None
    tick_time = None
    tick_freshness = "unknown"
    if mt5.symbol_select(symbol, True):
        tick = mt5.symbol_info_tick(symbol)
        if tick is not None:
            tick_age = round(tick_age_seconds(tick.time), 2)
            tick_time = datetime.fromtimestamp(tick.time, tz=timezone.utc).isoformat()
            tick_freshness = freshness_label(tick_age)

    diagnostic = summarize_bridge_health({
        "connected": connected,
        "account_logged_in": logged_in,
        "tick_age_seconds": tick_age,
    })
    return {
        "connected": connected,
        "terminal": info.name if info else None,
        "account_logged_in": logged_in,
        "symbol": symbol,
        "tick_time": tick_time,
        "tick_age_seconds": tick_age,
        "tick_freshness": tick_freshness,
        "diagnostics": diagnostic,
        **response_meta(),
    }

@app.get("/symbol")
@terminal_session
def symbol_info(symbol: str = Query("XAUUSD", min_length=1, max_length=32)):
    if not mt5.symbol_select(symbol, True):
        raise HTTPException(status_code=404, detail=f"Symbol unavailable: {symbol}")
    info = mt5.symbol_info(symbol)
    if info is None:
        raise HTTPException(status_code=404, detail=f"No symbol info: {symbol}")
    result = {
        "symbol": info.name,
        "digits": int(info.digits),
        "point": float(info.point),
        "spread_points": int(info.spread),
        "bid": float(info.bid),
        "ask": float(info.ask),
        "trade_allowed": bool(info.trade_mode),
        **response_meta(),
    }
    return result


@app.get("/candles")
@terminal_session
def candles(
    symbol: str = Query("XAUUSD", min_length=1, max_length=32),
    timeframe: str = Query("M5"),
    count: int = Query(300, ge=1, le=2000),
):
    timeframe = timeframe.upper()
    if timeframe not in TIMEFRAMES:
        raise HTTPException(status_code=400, detail="timeframe must be M5, M15, or H1")
    if not mt5.symbol_select(symbol, True):
        raise HTTPException(status_code=404, detail=f"Symbol unavailable: {symbol}")
    rates = mt5.copy_rates_from_pos(symbol, TIMEFRAMES[timeframe], 0, count)
    if rates is None or len(rates) == 0:
        error = mt5.last_error()
        raise HTTPException(status_code=503, detail=f"No candle data: {error}")
    items = []
    for row in rates:
        timestamp = datetime.fromtimestamp(int(row["time"]), tz=timezone.utc).isoformat()
        items.append({
            "time": timestamp,
            "open": float(row["open"]), "high": float(row["high"]),
            "low": float(row["low"]), "close": float(row["close"]),
            "tick_volume": int(row["tick_volume"]), "spread": int(row["spread"]),
        })
    return {"symbol": symbol, "timeframe": timeframe, "count": len(items), "candles": items, **response_meta()}


@app.get("/analysis")
@terminal_session
def analysis(
    symbol: str = Query("XAUUSD", min_length=1, max_length=32),
    timeframe: str = Query("M5"),
    count: int = Query(300, ge=60, le=2000),
):
    """Return a rule-based directional bias; never places an order."""
    timeframe = timeframe.upper()
    if timeframe not in TIMEFRAMES:
        raise HTTPException(status_code=400, detail="timeframe must be M5, M15, or H1")
    if not mt5.symbol_select(symbol, True):
        raise HTTPException(status_code=404, detail=f"Symbol unavailable: {symbol}")
    rates = mt5.copy_rates_from_pos(symbol, TIMEFRAMES[timeframe], 0, count)
    if rates is None or len(rates) == 0:
        error = mt5.last_error()
        raise HTTPException(status_code=503, detail=f"No candle data: {error}")
    rows = [{
        "time": datetime.fromtimestamp(int(row["time"]), tz=timezone.utc).isoformat(),
        "open": float(row["open"]), "high": float(row["high"]),
        "low": float(row["low"]), "close": float(row["close"]),
    } for row in rates]
    return {"symbol": symbol, "timeframe": timeframe, **analyze(rows), **response_meta()}


@app.get("/multi-analysis")
@terminal_session
def multi_analysis(
    symbol: str = Query("XAUUSD", min_length=1, max_length=32),
    count: int = Query(300, ge=60, le=2000),
):
    """Compare M5, M15, and H1 biases; missing or conflicting data returns WAIT."""
    if not mt5.symbol_select(symbol, True):
        raise HTTPException(status_code=404, detail=f"Symbol unavailable: {symbol}")

    analyses = {}
    for timeframe in ("M5", "M15", "H1"):
        rates = mt5.copy_rates_from_pos(symbol, TIMEFRAMES[timeframe], 0, count)
        if rates is None or len(rates) < 60:
            raise HTTPException(
                status_code=503,
                detail=f"Insufficient {timeframe} candle data for multi-timeframe analysis",
            )
        rows = [{
            "time": datetime.fromtimestamp(int(row["time"]), tz=timezone.utc).isoformat(),
            "open": float(row["open"]), "high": float(row["high"]),
            "low": float(row["low"]), "close": float(row["close"]),
        } for row in rates]
        analyses[timeframe] = {"timeframe": timeframe, **analyze(rows)}

    combined = combine_timeframes(analyses)
    return {
        "symbol": symbol,
        "timeframes": analyses,
        "combined": combined,
        **response_meta(),
    }


@app.get("/structure")
@terminal_session
def structure(
    symbol: str = Query("XAUUSD", min_length=1, max_length=32),
    timeframe: str = Query("M5"),
    count: int = Query(300, ge=60, le=2000),
):
    """Describe swing BOS and liquidity sweeps using closed candles only."""
    timeframe = timeframe.upper()
    if timeframe not in TIMEFRAMES:
        raise HTTPException(status_code=400, detail="timeframe must be M5, M15, or H1")
    if not mt5.symbol_select(symbol, True):
        raise HTTPException(status_code=404, detail=f"Symbol unavailable: {symbol}")
    rates = mt5.copy_rates_from_pos(symbol, TIMEFRAMES[timeframe], 0, count)
    if rates is None or len(rates) < 60:
        raise HTTPException(status_code=503, detail=f"Insufficient {timeframe} candle data for market structure")
    rows = [{
        "time": datetime.fromtimestamp(int(row["time"]), tz=timezone.utc).isoformat(),
        "open": float(row["open"]), "high": float(row["high"]),
        "low": float(row["low"]), "close": float(row["close"]),
    } for row in rates]
    return {"symbol": symbol, "timeframe": timeframe, **market_structure(rows), **response_meta()}


@app.get("/confluence")
@terminal_session
def confluence(
    symbol: str = Query("XAUUSD", min_length=1, max_length=32),
    count: int = Query(300, ge=60, le=2000),
):
    """Combine M5/M15/H1 alignment with M5 structure; research-only score."""
    if not mt5.symbol_select(symbol, True):
        raise HTTPException(status_code=404, detail=f"Symbol unavailable: {symbol}")
    analyses = {}
    candle_rows = {}
    for timeframe in ("M5", "M15", "H1"):
        rates = mt5.copy_rates_from_pos(symbol, TIMEFRAMES[timeframe], 0, count)
        if rates is None or len(rates) < 60:
            raise HTTPException(status_code=503, detail=f"Insufficient {timeframe} data for confluence")
        rows = [{
            "time": datetime.fromtimestamp(int(row["time"]), tz=timezone.utc).isoformat(),
            "open": float(row["open"]), "high": float(row["high"]),
            "low": float(row["low"]), "close": float(row["close"]),
        } for row in rates]
        candle_rows[timeframe] = rows
        analyses[timeframe] = {"timeframe": timeframe, **analyze(rows)}
    combined = combine_timeframes(analyses)
    structure_result = market_structure(candle_rows["M5"])
    result = confluence_score(combined, structure_result)
    return {
        "symbol": symbol,
        "timeframes": {key: value["signal"] for key, value in analyses.items()},
        "combined": combined,
        "structure": structure_result,
        "confluence": result,
        **response_meta(),
    }


@app.get("/latest")
@terminal_session
def latest(symbol: str = Query("XAUUSD", min_length=1, max_length=32)):
    if not mt5.symbol_select(symbol, True):
        raise HTTPException(status_code=404, detail=f"Symbol unavailable: {symbol}")
    tick = mt5.symbol_info_tick(symbol)
    if tick is None:
        raise HTTPException(status_code=503, detail="No tick data")
    timestamp = datetime.fromtimestamp(tick.time, tz=timezone.utc).isoformat()
    age = round(tick_age_seconds(tick.time), 2)
    result = {
        "symbol": symbol,
        "time": timestamp,
        "bid": float(tick.bid), "ask": float(tick.ask),
        "tick_age_seconds": age,
        "tick_freshness": freshness_label(age),
        **response_meta(),
    }
    return result
