"""ARVAN AI CSV replay baseline (research only; no order execution).

Reads an OHLC CSV with columns time, open, high, low, close. Produces a
simple, transparent next-bar directional replay report. This is NOT the live
ARVAN confluence strategy and must not be interpreted as a profitability claim.
"""
import argparse
import csv
import json
import math
from pathlib import Path


def load_candles(path):
    rows = []
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"time", "open", "high", "low", "close"}
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise ValueError("CSV must contain columns: time, open, high, low, close")
        for row in reader:
            candle = {"time": row["time"]}
            for key in ("open", "high", "low", "close"):
                value = float(row[key])
                if not math.isfinite(value):
                    raise ValueError(f"Non-finite {key} value at row {reader.line_num}")
                candle[key] = value
            if candle["high"] < candle["low"]:
                raise ValueError(f"high < low at row {reader.line_num}")
            rows.append(candle)
    if len(rows) < 3:
        raise ValueError("At least 3 candles are required")
    return rows


def replay(candles, horizon=1, cost_per_round_trip=0.0):
    """For each close, take its close-to-close direction; evaluate next-bar entry
    and horizon-bar exit. This naive baseline is deliberately not a strategy.
    """
    if horizon < 1:
        raise ValueError("horizon must be >= 1")
    if cost_per_round_trip < 0:
        raise ValueError("cost_per_round_trip must be >= 0")
    outcomes = []
    # Direction is inferred only from the candle just closed. Entry at next open,
    # exit at horizon close; last rows excluded because future outcome unavailable.
    for i in range(1, len(candles) - horizon):
        previous_close = candles[i - 1]["close"]
        signal_close = candles[i]["close"]
        if signal_close == previous_close:
            continue
        direction = 1 if signal_close > previous_close else -1
        entry_idx = i + 1
        exit_idx = i + horizon
        if exit_idx >= len(candles):
            break
        entry = candles[entry_idx]["open"]
        exit_price = candles[exit_idx]["close"]
        gross = (exit_price - entry) * direction
        net = gross - cost_per_round_trip
        outcomes.append({"signal_time": candles[i]["time"],
                         "entry_time": candles[entry_idx]["time"],
                         "exit_time": candles[exit_idx]["time"],
                         "direction": "UP" if direction > 0 else "DOWN",
                         "gross_points": round(gross, 8),
                         "net_points": round(net, 8),
                         "win": net > 0})
    count = len(outcomes)
    wins = sum(item["win"] for item in outcomes)
    net_values = [item["net_points"] for item in outcomes]
    equity = peak = max_drawdown = 0.0
    for value in net_values:
        equity += value
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, peak - equity)
    return {
        "disclaimer": "Research-only naive directional replay; not ARVAN's live strategy, not a validated trading edge, and no orders are sent.",
        "candles": len(candles),
        "horizon_bars": horizon,
        "round_trip_cost_price_points": cost_per_round_trip,
        "observations": count,
        "wins": wins,
        "losses_or_flat": count - wins,
        "win_rate_percent": round(100 * wins / count, 3) if count else None,
        "mean_net_points": round(sum(net_values) / count, 8) if count else None,
        "total_net_points": round(sum(net_values), 8),
        "max_drawdown_points": round(max_drawdown, 8),
        "results": outcomes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", help="OHLC CSV path")
    parser.add_argument("--horizon", type=int, default=1, help="Bars from entry to exit (default: 1)")
    parser.add_argument("--cost", type=float, default=0.0, help="Round-trip cost in price points (default: 0)")
    parser.add_argument("--output", help="Optional JSON report path")
    args = parser.parse_args()
    report = replay(load_candles(args.csv_path), args.horizon, args.cost)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
