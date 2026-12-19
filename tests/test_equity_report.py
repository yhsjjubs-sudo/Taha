import pytest

from tools.arvan_equity_report import summarize_equity


def test_equity_report_tracks_net_and_drawdown():
    report = summarize_equity([1000, 1100, 1050, 1200, 900, 950])
    assert report.observations == 6
    assert report.start_equity == 1000
    assert report.end_equity == 950
    assert report.net_change == -50
    assert report.net_change_percent == pytest.approx(-5)
    assert report.peak_equity == 1200
    assert report.max_drawdown_amount == 300
    assert report.max_drawdown_percent == pytest.approx(25)


def test_rejects_too_short_series():
    with pytest.raises(ValueError):
        summarize_equity([1000])


@pytest.mark.parametrize("values", [[1000, 0], [1000, -3], [1000, float("nan")]])
def test_rejects_invalid_equity_values(values):
    with pytest.raises(ValueError):
        summarize_equity(values)
