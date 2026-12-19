"""Research-only drawdown and risk guardrail calculations; no trading integration."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class RiskSnapshot:
    equity: float
    peak_equity: float
    drawdown_amount: float
    drawdown_percent: float
    remaining_loss_budget: float
    status: str


def assess_drawdown(
    current_equity: float,
    peak_equity: float,
    max_drawdown_percent: float,
    *,
    reference_equity: float | None = None,
    daily_loss_percent: float | None = None,
    day_start_equity: float | None = None,
) -> RiskSnapshot:
    """Compare equity to peak and optional day-start limits.

    The remaining budget is computed against reference_equity (default peak_equity)
    and the configured maximum drawdown. It is an informational estimate only.
    """
    required = (current_equity, peak_equity, max_drawdown_percent)
    if not all(math.isfinite(x) for x in required):
        raise ValueError("Inputs must be finite")
    if current_equity <= 0 or peak_equity <= 0:
        raise ValueError("Equity values must be positive")
    if not 0 < max_drawdown_percent <= 100:
        raise ValueError("max_drawdown_percent must be in (0, 100]")
    if reference_equity is None:
        reference_equity = peak_equity
    if not math.isfinite(reference_equity) or reference_equity <= 0:
        raise ValueError("reference_equity must be positive and finite")

    dd_amount = max(0.0, peak_equity - current_equity)
    dd_pct = dd_amount / peak_equity * 100.0
    budget = max(0.0, reference_equity * max_drawdown_percent / 100.0 - dd_amount)
    status = "within_configured_drawdown_limit"
    if dd_pct >= max_drawdown_percent:
        status = "drawdown_limit_reached_or_exceeded"

    if daily_loss_percent is not None or day_start_equity is not None:
        if daily_loss_percent is None or day_start_equity is None:
            raise ValueError("Provide both daily_loss_percent and day_start_equity")
        if not math.isfinite(daily_loss_percent) or not math.isfinite(day_start_equity):
            raise ValueError("Daily inputs must be finite")
        if not 0 < daily_loss_percent <= 100 or day_start_equity <= 0:
            raise ValueError("Invalid daily limit or day-start equity")
        daily_loss = max(0.0, day_start_equity - current_equity)
        if daily_loss >= day_start_equity * daily_loss_percent / 100.0:
            status = "daily_loss_limit_reached_or_exceeded"

    return RiskSnapshot(current_equity, peak_equity, dd_amount, dd_pct, budget, status)
