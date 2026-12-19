# ARVAN AI — MT5 read-only API

این سرویس فقط داده‌های قیمت و کندل را از MetaTrader 5 بازخوانی می‌کند. API فعلاً فقط endpointهای **GET** دارد و هیچ تابعی برای ارسال سفارش یا معامله ندارد.

## Requirements
- Windows VPS/PC with MetaTrader 5 installed and logged into a demo account.
- Python compatible with the installed MetaTrader5 package.
- Keep the MT5 terminal running and logged in.

## Quick start (Windows CMD)
Run these commands from the repository root:

```bat
py -m pip install -r backend\requirements.txt
py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Then open:
- API docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health
- Latest quote: http://127.0.0.1:8000/latest?symbol=XAUUSD

The repository also provides `run_arvan_api_demo.bat` for a guided Windows launch.

## Endpoints
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | MT5 connection, login and tick freshness diagnostics |
| GET | `/latest?symbol=XAUUSD` | Latest bid/ask quote and tick age |
| GET | `/symbol?symbol=XAUUSD` | Symbol digits, point, spread and quote |
| GET | `/candles?symbol=XAUUSD&timeframe=M5&count=300` | Candle data; timeframe M5, M15 or H1 |
| GET | `/analysis?symbol=XAUUSD&timeframe=M5&count=300` | EMA20/EMA50, RSI14, ATR14 and rule-based directional bias |
| GET | `/multi-analysis?symbol=XAUUSD&count=300` | M5/M15/H1 alignment |
| GET | `/structure?symbol=XAUUSD&timeframe=M5&count=300` | Swing structure / BOS / liquidity sweep diagnostics |
| GET | `/confluence?symbol=XAUUSD&count=300` | Research-only combined confluence score |

Signals such as `BUY_BIAS`, `SELL_BIAS`, or `WAIT` are informational outputs, not validated or guaranteed trading signals.

## Optional API key (recommended if another local app calls the API)
Set a key in the same CMD window before starting Uvicorn:

```bat
set ARVAN_API_KEY=replace-with-a-long-random-secret
py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

When this environment variable is set, send the key in the `X-API-Key` HTTP header. Do not paste the secret into GitHub, source files, screenshots, or public chats. If unset, the API key check is disabled; loopback binding is still the default.

## Security and operating limits
- Bind to `127.0.0.1` by default. **Do not bind to `0.0.0.0` or expose this service directly to the public internet.**
- Configure `ARVAN_ALLOWED_ORIGINS` only with exact trusted browser origins; default is localhost origins.
- Use a demo account while testing. `orders_enabled` is reported as false; this bridge is read-only.
- Keep secrets out of repository files. Prefer environment variables.
- This API and its analytical outputs are not investment advice and do not guarantee profitability.
