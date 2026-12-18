"""ARVAN AI MT5 read-only bridge. No trade/order endpoints are implemented."""
from datetime import datetime, timezone
import os

import MetaTrader5 as mt5
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from backend.analysis import analyze

app = FastAPI(title="ARVAN AI MT5 Bridge", version="0.1.1")

# Configure allowed web origins through ARVAN_ALLOWED_ORIGINS (comma-separated).
# Keep the bridge bound to localhost unless a secure, authenticated deployment is configured.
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

TIMEFRAMES = {
    "M5": mt5.TIMEFRAME_M5,
    "M15": mt5.TIMEFRAME_M15,
    "H1": mt5.TIMEFRAME_H1,
}


def connect_terminal():
    if not mt5.initialize():
        raise HTTPException(
            status_code=503,
            detail=f"MT5 initialize failed: {mt5.last_error()}",
        )


@app.get("/")
def root():
    return {"name": "ARVAN AI MT5 Bridge", "mode": "read-only", "orders_enabled": False}


@app.get("/health")
def health():
    ok = mt5.initialize()
    if not ok:
        return {"connected": False, "error": str(mt5.last_error()), "orders_enabled": False}
    info = mt5.terminal_info()
    account = mt5.account_info()
    result = {
        "connected": info is not None and bool(info.connected),
        "terminal": info.name if info else None,
        "account_logged_in": account is not None,
        "orders_enabled": False,
    }
    mt5.shutdown()
    return result


@app.get("/symbol")
def symbol_info(symbol: str = Query("XAUUSD", min_length=1, max_length=32)):
    connect_terminal()
    if not mt5.symbol_select(symbol, True):
        mt5.shutdown()
        raise HTTPException(status_code=404, detail=f"Symbol unavailable: {symbol}")
    info = mt5.symbol_info(symbol)
    if info is None:
        mt5.shutdown()
        raise HTTPException(status_code=404, detail=f"No symbol info: {symbol}")
    result = {
        "symbol": info.name,
        "digits": int(info.digits),
        "point": float(info.point),
        "spread_points": int(info.spread),
        "bid": float(info.bid),
        "ask": float(info.ask),
        "trade_allowed": bool(info.trade_mode),
    }
    mt5.shutdown()
    return result


@app.get("/candles")
def candles(
    symbol: str = Query("XAUUSD", min_length=1, max_length=32),
    timeframe: str = Query("M5"),
    count: int = Query(300, ge=1, le=2000),
):
    timeframe = timeframe.upper()
    if timeframe not in TIMEFRAMES:
        raise HTTPException(status_code=400, detail="timeframe must be M5, M15, or H1")
    connect_terminal()
    if not mt5.symbol_select(symbol, True):
        mt5.shutdown()
        raise HTTPException(status_code=404, detail=f"Symbol unavailable: {symbol}")
    rates = mt5.copy_rates_from_pos(symbol, TIMEFRAMES[timeframe], 0, count)
    if rates is None or len(rates) == 0:
        error = mt5.last_error()
        mt5.shutdown()
        raise HTTPException(status_code=503, detail=f"No candle data: {error}")
    # MT5 returns a NumPy structured array; avoid boolean coercion of arrays.
    items = []
    for row in rates:
        timestamp = datetime.fromtimestamp(int(row["time"]), tz=timezone.utc).isoformat()
        items.append({
            "time": timestamp,
            "open": float(row["open"]),
            "high": float(row["high"]),
            "low": float(row["low"]),
            "close": float(row["close"]),
            "tick_volume": int(row["tick_volume"]),
            "spread": int(row["spread"]),
        })
    mt5.shutdown()
    return {"symbol": symbol, "timeframe": timeframe, "count": len(items), "candles": items}


@app.get("/analysis")
def analysis(
    symbol: str = Query("XAUUSD", min_length=1, max_length=32),
    timeframe: str = Query("M5"),
    count: int = Query(300, ge=60, le=2000),
):
    """Return a rule-based directional bias; never places an order."""
    timeframe = timeframe.upper()
    if timeframe not in TIMEFRAMES:
        raise HTTPException(status_code=400, detail="timeframe must be M5, M15, or H1")
    connect_terminal()
    if not mt5.symbol_select(symbol, True):
        mt5.shutdown()
        raise HTTPException(status_code=404, detail=f"Symbol unavailable: {symbol}")
    rates = mt5.copy_rates_from_pos(symbol, TIMEFRAMES[timeframe], 0, count)
    if rates is None or len(rates) == 0:
        error = mt5.last_error()
        mt5.shutdown()
        raise HTTPException(status_code=503, detail=f"No candle data: {error}")
    rows = []
    for row in rates:
        rows.append({
            "time": datetime.fromtimestamp(int(row["time"]), tz=timezone.utc).isoformat(),
            "open": float(row["open"]),
            "high": float(row["high"]),
            "low": float(row["low"]),
            "close": float(row["close"]),
        })
    mt5.shutdown()
    return {"symbol": symbol, "timeframe": timeframe, **analyze(rows)}


@app.get("/latest")
def latest(symbol: str = Query("XAUUSD", min_length=1, max_length=32)):
    connect_terminal()
    if not mt5.symbol_select(symbol, True):
        mt5.shutdown()
        raise HTTPException(status_code=404, detail=f"Symbol unavailable: {symbol}")
    tick = mt5.symbol_info_tick(symbol)
    if tick is None:
        mt5.shutdown()
        raise HTTPException(status_code=503, detail="No tick data")
    result = {
        "symbol": symbol,
        "time": datetime.fromtimestamp(tick.time, tz=timezone.utc).isoformat(),
        "bid": float(tick.bid),
        "ask": float(tick.ask),
    }
    mt5.shutdown()
    return result
