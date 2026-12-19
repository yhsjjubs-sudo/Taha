"""Research-only position sizing math. Does not connect to a broker or place orders."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class SizingResult:
    risk_budget: float
    risk_per_lot: float
    raw_lots: float
    lots: float
    estimated_risk: float
    status: str


def calculate_position_size(
    equity: float,
    risk_percent: float,
    stop_distance: float,
    tick_size: float,
    tick_value_per_lot: float,
    lot_step: float,
    min_lot: float = 0.0,
    max_lot: float = math.inf,
) -> SizingResult:
    """Size volume from user-supplied instrument specs.

    tick_value_per_lot must be in account currency per tick for one lot.
    All distances use the same price units. Volume is rounded DOWN to lot_step.
    """
    vals = (equity, risk_percent, stop_distance, tick_size,
            tick_value_per_lot, lot_step, min_lot)
    if not all(math.isfinite(v) for v in vals):
        raise ValueError("Inputs must be finite numbers")
    if equity <= 0 or not 0 < risk_percent <= 100:
        raise ValueError("equity must be positive and risk_percent in (0, 100]")
    if stop_distance <= 0 or tick_size <= 0 or tick_value_per_lot <= 0 or lot_step <= 0:
        raise ValueError("stop distance, tick size, tick value, and lot step must be positive")
    if min_lot < 0 or max_lot <= 0 or min_lot > max_lot:
        raise ValueError("Invalid minimum/maximum volume")

    budget = equity * risk_percent / 100.0
    risk_per_lot = (stop_distance / tick_size) * tick_value_per_lot
    raw = budget / risk_per_lot
    capped = min(raw, max_lot)
    # Tiny epsilon protects exact step boundaries from floating-point artifacts.
    lots = math.floor((capped + 1e-12) / lot_step) * lot_step
    lots = round(lots, 10)
    if lots < min_lot:
        return SizingResult(budget, risk_per_lot, raw, 0.0, 0.0,
                            "below_minimum_volume; no valid size")
    return SizingResult(budget, risk_per_lot, raw, lots, lots * risk_per_lot,
                        "estimated_only; broker costs/slippage not included")
