import pytest

from tools.arvan_risk_calculator import calculate_position_size


def test_volume_rounds_down_and_risk_within_budget():
    result = calculate_position_size(
        equity=10000, risk_percent=1, stop_distance=2,
        tick_size=0.1, tick_value_per_lot=1, lot_step=0.01,
        min_lot=0.01, max_lot=10,
    )
    assert result.risk_budget == 100
    assert result.risk_per_lot == 20
    assert result.lots == 5.0
    assert result.estimated_risk <= result.risk_budget


def test_below_minimum_returns_zero_not_forced_minimum():
    result = calculate_position_size(
        equity=100, risk_percent=1, stop_distance=100,
        tick_size=0.01, tick_value_per_lot=1, lot_step=0.01,
        min_lot=0.01,
    )
    assert result.lots == 0
    assert result.status.startswith("below_minimum")


@pytest.mark.parametrize("kwargs", [
    {"equity": 0},
    {"risk_percent": 0},
    {"risk_percent": 101},
    {"stop_distance": 0},
    {"tick_size": 0},
    {"tick_value_per_lot": 0},
    {"lot_step": 0},
])
def test_rejects_invalid_values(kwargs):
    defaults = dict(equity=1000, risk_percent=1, stop_distance=1,
                    tick_size=0.01, tick_value_per_lot=1, lot_step=0.01)
    defaults.update(kwargs)
    with pytest.raises(ValueError):
        calculate_position_size(**defaults)


def test_max_volume_cap_applies():
    result = calculate_position_size(
        equity=100000, risk_percent=10, stop_distance=0.1,
        tick_size=0.1, tick_value_per_lot=1, lot_step=0.1,
        max_lot=2,
    )
    assert result.lots == 2
