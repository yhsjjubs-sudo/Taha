"""Research-only utility to summarize a time-ordered equity series."""
from dataclasses import dataclass
import math
from typing import Iterable


@dataclass(frozen=True)
class EquityStats:
    observations: int
    start_equity: float
    end_equity: float
    net_change: float
    net_change_percent: float
    peak_equity: float
    max_drawdown_amount: float
    max_drawdown_percent: float


def summarize_equity(values: Iterable[float]) -> EquityStats:
    series = list(values)
    if len(series) < 2:
        raise ValueError("At least two equity observations are required")
    if not all(math.isfinite(v) and v > 0 for v in series):
        raise ValueError("Equity observations must be finite and positive")

    start, end = series[0], series[-1]
    peak = series[0]
    max_amount = 0.0
    max_percent = 0.0
    for value in series:
        peak = max(peak, value)
        amount = peak - value
        percent = amount / peak * 100.0
        max_amount = max(max_amount, amount)
        max_percent = max(max_percent, percent)

    net = end - start
    return EquityStats(
        observations=len(series),
        start_equity=start,
        end_equity=end,
        net_change=net,
        net_change_percent=net / start * 100.0,
        peak_equity=max(series),
        max_drawdown_amount=max_amount,
        max_drawdown_percent=max_percent,
    )
