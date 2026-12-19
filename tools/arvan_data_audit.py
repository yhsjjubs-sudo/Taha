"""ARVAN CSV market-data audit. Research utility only; never sends orders."""
import argparse
import csv
import json
import math
from datetime import datetime
from pathlib import Path
from statistics import median


def audit_csv(path, expected_minutes=5):
    if not isinstance(expected_minutes, int) or isinstance(expected_minutes, bool) or expected_minutes <= 0:
        raise ValueError("expected_minutes must be a positive integer")
    rows = []
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"time", "open", "high", "low", "close"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError("CSV requires time, open, high, low, close columns")
        for line, raw in enumerate(reader, start=2):
            try:
                values = {key: float(raw[key]) for key in ("open", "high", "low", "close")}
            except (TypeError, ValueError, KeyError) as exc:
                raise ValueError(f"Invalid OHLC at CSV line {line}") from exc
            if not all(math.isfinite(v) for v in values.values()):
                raise ValueError(f"Non-finite OHLC at CSV line {line}")
            if values["high"] < max(values["open"], values["close"]) or values["low"] > min(values["open"], values["close"]) or values["high"] < values["low"]:
                raise ValueError(f"Inconsistent OHLC at CSV line {line}")
            try:
                stamp = datetime.fromisoformat(raw["time"].replace("Z", "+00:00"))
            except (ValueError, TypeError, AttributeError) as exc:
                raise ValueError(f"Invalid ISO timestamp at CSV line {line}") from exc
            row = {"time": stamp, **values}
            if raw.get("spread") not in (None, ""):
                try:
                    spread = float(raw["spread"])
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"Invalid spread at CSV line {line}") from exc
                if not math.isfinite(spread) or spread < 0:
                    raise ValueError(f"Invalid spread at CSV line {line}") from None
                row["spread"] = spread
            rows.append(row)

    duplicate_count = 0
    out_of_order_count = 0
    gaps = 0
    gap_minutes = 0
    for previous, current in zip(rows, rows[1:]):
        try:
            delta = (current["time"] - previous["time"]).total_seconds() / 60
        except TypeError as exc:
            raise ValueError("Timestamps must consistently include or omit timezone information") from exc
        if delta == 0:
            duplicate_count += 1
        elif delta < 0:
            out_of_order_count += 1
        elif delta > expected_minutes:
            gaps += 1
            gap_minutes += max(0, round(delta - expected_minutes))

    spreads = [row["spread"] for row in rows if "spread" in row]
    n = len(rows)
    return {
        "status": "ok" if n >= 3 and duplicate_count == 0 and out_of_order_count == 0 else "warning",
        "rows": n,
        "first_time": rows[0]["time"].isoformat() if rows else None,
        "last_time": rows[-1]["time"].isoformat() if rows else None,
        "expected_interval_minutes": expected_minutes,
        "duplicate_adjacent_timestamps": duplicate_count,
        "out_of_order_adjacent_timestamps": out_of_order_count,
        "gaps_over_expected_interval": gaps,
        "estimated_missing_minutes": gap_minutes,
        "spread_rows": len(spreads),
        "spread_min": min(spreads) if spreads else None,
        "spread_median": median(spreads) if spreads else None,
        "spread_max": max(spreads) if spreads else None,
        "disclaimer": "Data-quality diagnostics only. Gaps may reflect market closures; this report does not validate strategy performance or place orders.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path")
    parser.add_argument("--interval", type=int, default=5, help="Expected candle interval in minutes")
    parser.add_argument("--output", help="Optional JSON output file")
    args = parser.parse_args()
    result = audit_csv(args.csv_path, args.interval)
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
