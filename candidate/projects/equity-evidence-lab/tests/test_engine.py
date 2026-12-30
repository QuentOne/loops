from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lab.data import load_close
from lab.engine import backtest, metrics, sharpe_difference_t, sma_weight

EXCERPT = Path(__file__).parent / "data" / "sp500_1990_1991.csv"


def series(values):
    return pd.Series(values, index=pd.bdate_range("2000-01-03", periods=len(values)), dtype=float)


def test_hand_worked_example():
    # day            0     1     2     3     4      5
    close = series([100,  100,  110,  99,   108.9, 108.9])
    weight = series([0.5, 1,    0,    0,    1,     1])
    # Index return:       0    +10%  -10%  +10%    0%
    #
    # The weight of day 0 is traded at close 1 and earns the return of day 2.
    # At 10 bps, a weight change of 1 costs 0.001.
    #
    # day 2: hold 0.5, bought 0.5: 0.5 x 10%  - 0.0005 =  0.0495
    # day 3: hold 1,   bought 0.5: 1 x -10%   - 0.0005 = -0.1005
    # day 4: hold 0,   sold 1:     0          - 0.0010 = -0.0010
    # day 5: hold 0,   no trade:   0
    result = backtest(close, weight, cost_bps=10)
    assert list(result.index) == list(close.index[2:])
    assert result["held"].tolist() == [0.5, 1, 0, 0]
    assert result["turnover"].tolist() == [0.5, 0.5, 1, 0]
    assert result["cost"].tolist() == pytest.approx([0.0005, 0.0005, 0.001, 0])
    assert result["net"].tolist() == pytest.approx([0.0495, -0.1005, -0.001, 0])


@pytest.mark.parametrize("decision_day, earned", [(3, 0.5), (4, 0), (5, 0)])
def test_only_a_decision_two_closes_earlier_earns_a_jump(decision_day, earned):
    # The index jumps 50% between close 4 and close 5. Deciding at close 4 (or 5)
    # is too late: a shorter lag would earn the jump and fail here.
    close = series([100, 100, 100, 100, 100, 150, 150, 150])
    weight = series([0.0] * 8)
    weight.iloc[decision_day] = 1
    assert backtest(close, weight, 0)["net"].sum() == pytest.approx(earned)


@pytest.mark.parametrize("t", [199, 260, 385, 480])
def test_later_prices_do_not_change_earlier_positions(t):
    close = load_close(EXCERPT)
    changed = close.copy()
    changed.iloc[t + 1:] *= np.where(np.arange(len(close) - t - 1) % 2, 0.2, 5.0)
    before, after = sma_weight(close, 200), sma_weight(changed, 200)
    pd.testing.assert_series_equal(before.iloc[:t + 1], after.iloc[:t + 1])
    assert not before.iloc[t + 1:].equals(after.iloc[t + 1:])
    # Positions held up to two closes later were all decided by day t.
    last = close.index[t + 2]
    pd.testing.assert_series_equal(backtest(close, before, 5)["held"][:last],
                                   backtest(changed, after, 5)["held"][:last])


def test_signal_uses_the_mean_of_exactly_the_window():
    weight = sma_weight(series([10, 11, 9, 9, 12]), 3)
    # means from day 2: 10, 9.67, 10
    assert weight.isna().tolist() == [True, True, False, False, False]
    assert weight.iloc[2:].tolist() == [0, 0, 1]


def test_backtest_rejects_a_gap_in_the_weights():
    with pytest.raises(ValueError):
        backtest(series([1, 2, 3, 4]), series([1, np.nan, 1, 1]), 0)


def test_metrics_on_known_returns():
    days = pd.DataFrame({"net": [-0.1, 0.2, -0.05, 0.1], "turnover": [1, 0, 0, 1],
                         "cost": [0.001, 0, 0, 0.001], "held": [1, 1, 1, 0]})
    measured = metrics(days)
    # mean 0.0375; squared deviations sum to 0.056875
    deviation = (0.056875 / 3) ** 0.5
    assert measured["return"] == pytest.approx((0.9 * 1.2 * 0.95 * 1.1) ** 63 - 1)
    assert measured["volatility"] == pytest.approx(deviation * 252 ** 0.5)
    assert measured["sharpe"] == pytest.approx(0.0375 / deviation * 252 ** 0.5)
    assert measured["max_drawdown"] == pytest.approx(-0.1)  # from the starting value
    assert measured["turnover"] == pytest.approx(2 * 63)
    assert measured["exposure"] == 0.75


def test_sharpe_difference_t_against_simulation():
    # Two unrelated series with equal true Sharpe: the statistic should have
    # mean near 0 and standard deviation near 1.
    draws = np.random.default_rng(0).normal(0.0005, 0.01, (400, 2, 1000))
    stats = [sharpe_difference_t(pd.Series(a), pd.Series(2 * b)) for a, b in draws]
    assert abs(np.mean(stats)) < 0.15
    assert 0.9 < np.std(stats) < 1.1
