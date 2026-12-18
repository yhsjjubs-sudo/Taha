# ARVAN AI — MT5 read-only API

This backend reads quotes and candles from an already-running MetaTrader 5 terminal. It deliberately exposes **GET-only endpoints** and contains no order placement functions.

## Requirements
- Windows machine/VPS with MetaTrader 5 installed and logged into a demo account
- Python 3.10+ matching the installed MetaTrader5 package compatibility
- MT5 terminal open; enable API access only as needed

## Setup (Windows CMD)
From the repository root:

```bat
py -m pip install -r backend\requirements.txt
py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for interactive API documentation.

## Endpoints
- `GET /health` — terminal connection status
- `GET /latest?symbol=XAUUSD` — latest bid/ask tick
- `GET /symbol?symbol=XAUUSD` — symbol metadata
- `GET /candles?symbol=XAUUSD&timeframe=M5&count=300` — candle history (M5, M15, H1)\n- `GET /analysis?symbol=XAUUSD&timeframe=M5&count=300` — EMA20/EMA50, RSI14, ATR14 and rule-based directional bias (`BUY_BIAS`, `SELL_BIAS`, or `WAIT`). This is informational only, not a validated trading signal.

## Security
Default bind address is loopback (127.0.0.1). Do not expose this service directly to the public internet. If a browser frontend needs cross-origin access, configure `ARVAN_ALLOWED_ORIGINS` with exact trusted origins. This API is read-only and demo testing is recommended.
