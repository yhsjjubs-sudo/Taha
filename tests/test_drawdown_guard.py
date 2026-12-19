import pytest

from tools.arvan_drawdown_guard import assess_drawdown


def test_drawdown_amount_percent_and_budget():
    result = assess_drawdown(9500, 10000, 5)
    assert result.drawdown_amount == 500
    assert result.drawdown_percent == 5
    assert result.remaining_loss_budget == 0
    assert result.status == "drawdown_limit_reached_or_exceeded"


def test_within_limit():
    result = assess_drawdown(9800, 10000, 5)
    assert result.drawdown_percent == pytest.approx(2)
    assert result.remaining_loss_budget == pytest.approx(300)
    assert result.status == "within_configured_drawdown_limit"


def test_daily_limit_overrides_status():
    result = assess_drawdown(
        9700, 10000, 10, daily_loss_percent=2, day_start_equity=10000
    )
    assert result.status == "daily_loss_limit_reached_or_exceeded"


def test_daily_inputs_must_be_paired():
    with pytest.raises(ValueError):
        assess_drawdown(9900, 10000, 5, daily_loss_percent=2)


@pytest.mark.parametrize("current,peak,limit", [
    (0, 10000, 5), (10000, 0, 5), (10000, 10000, 0), (10000, 10000, 101)
])
def test_invalid_inputs(current, peak, limit):
    with pytest.raises(ValueError):
        assess_drawdown(current, peak, limit)
