from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lab.data import load_close
from lab.engine import (add_dividends, backtest, break_even_bps, daily_cash_rate, equal_weight_average,
                        metrics, monthly_volatility_weight, omitted_drift_cost, over_cash,
                        restoring_yield, reversal_weight, sharpe_difference_t, sma_weight,
                        turn_of_month_weight)
from run import rule_weights, trial_weights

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


def test_combination_by_hand():
    # day            0    1    2    3    4      5
    close = series([100, 100, 110, 99, 108.9, 108.9])
    weights = [series(w) for w in ([1, 0, 0, 0, 0, 0], [0, 1, 1, 1, 1, 1],
                                   [0, 0, 1, 1, 1, 1], [0.4, 0.4, 0.4, 0.8, 0.8, 0.8])]
    average = equal_weight_average(weights)
    assert average.tolist() == pytest.approx([0.35, 0.35, 0.6, 0.7, 0.7, 0.7])
    # Traded one close after each decision, at 10 bps, for the returns of days 2 to 5:
    # day 2: +10%, bought 0.35:            0.35 x 10%  - 0.00035 =  0.03465
    # day 3: -10%, rule 1 sells 1 and rule 2 buys 1, which nets to no trade: -0.035
    # day 4: +10%, bought 0.25 (rule 3):   0.6 x 10%   - 0.00025 =  0.05975
    # day 5:   0%, bought 0.1 (rule 4):                - 0.0001
    result = backtest(close, average, 10)
    assert result["turnover"].tolist() == pytest.approx([0.35, 0, 0.25, 0.1])
    assert result["cost"].tolist() == pytest.approx([0.00035, 0, 0.00025, 0.0001])
    assert result["net"].tolist() == pytest.approx([0.03465, -0.035, 0.05975, -0.0001])
    # Four separate accounts would trade 2, 1, 1 and 0.8: 1.2 on average, not 0.7.
    alone = [backtest(close, weight, 10)["turnover"].sum() for weight in weights]
    assert alone == pytest.approx([2, 1, 1, 0.8])
    assert result["turnover"].sum() == pytest.approx(0.7)
    # No weight while any rule is still warming up.
    assert equal_weight_average([series([np.nan, 1]), series([1, 0])]).isna().tolist() == [
        True, False]


def test_combination_is_the_plain_average_of_the_four_rules():
    close = load_close(EXCERPT)
    rules, combined = rule_weights(close), trial_weights(close)["combination"]
    by_hand = (rules["sma200"] + rules["turn_of_month"] + rules["reversal"]
               + rules["vol_target"]) / 4
    pd.testing.assert_series_equal(combined, by_hand)
    assert combined.first_valid_index() == close.index[199]


@pytest.mark.parametrize("t", [199, 260, 385, 480])
def test_later_prices_do_not_change_earlier_combination_weights(t):
    close = load_close(EXCERPT)
    changed = close.copy()
    changed.iloc[t + 1:] *= np.where(np.arange(len(close) - t - 1) % 2, 0.2, 5.0)
    before, after = (trial_weights(prices)["combination"] for prices in (close, changed))
    pd.testing.assert_series_equal(before.iloc[:t + 1], after.iloc[:t + 1], check_exact=True)
    assert not before.iloc[t + 1:].equals(after.iloc[t + 1:])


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


def rules_reading_ahead(rules, close):
    """Rules with a decision, on any day t, that changes with prices after t.

    Every third day is tried. One day would not do: a mean of 200 that reads one
    extreme price too many can still fall on the same side of today's close.
    """
    before, found = rules(close), set()
    for t in range(199, len(close) - 1, 3):
        for factor in (1e6, 1e-6):
            changed = close.copy()
            changed.iloc[t + 1:] *= factor
            after = rules(changed)
            found |= {name for name in before
                      if not before[name].iloc[:t + 1].equals(after[name].iloc[:t + 1])}
    return found


def test_no_rule_reads_a_later_price():
    close = load_close(EXCERPT)
    assert list(rule_weights(close)) == ["sma200", "turn_of_month", "reversal", "vol_target"]
    assert list(trial_weights(close)) == [*rule_weights(close), "combination"]
    assert rules_reading_ahead(trial_weights, close) == set()


def test_the_check_above_catches_every_kind_of_one_day_peek():
    def peeking(close):
        ahead, returns = close.shift(-1), close.pct_change()
        light = 4 * returns + 3 * returns.shift(1) + 2 * returns.shift(2) + returns.shift(-1)
        return {"price and mean": sma_weight(ahead, 200),
                "mean only": (close > ahead.rolling(200).mean()).astype(float),
                "price only": (ahead > close.rolling(200).mean()).astype(float),
                "all returns": reversal_weight(ahead),
                "lightest return": (light < 0).astype(float),
                "volatility": monthly_volatility_weight(ahead, 0.10, 21)}

    close = load_close(EXCERPT)
    assert rules_reading_ahead(peeking, close) == set(peeking(close))


# Every trading day from 27 January to 5 March 1999. February has 19 trading
# days: 15 February (Presidents' Day) is closed and the 28th is a Sunday.
EARLY_1999 = pd.DatetimeIndex(
    ["1999-01-27", "1999-01-28", "1999-01-29"]
    + [f"1999-02-{d:02}" for d in (1, 2, 3, 4, 5, 8, 9, 10, 11, 12, 16, 17, 18, 19, 22, 23, 24,
                                   25, 26)]
    + [f"1999-03-{d:02}" for d in (1, 2, 3, 4, 5)])


def test_turn_of_the_month_earns_the_last_day_and_the_first_three():
    # The price doubles every day, so each day held earns exactly 1.
    close = pd.Series(2.0 ** np.arange(len(EARLY_1999)), index=EARLY_1999)
    weight = turn_of_month_weight(close.index)
    # Decided two closes before the return: 27 January's decision is traded at
    # the close of the 28th and earns the return of the 29th, the month end.
    assert [f"{d:%m-%d}" for d in weight.index[weight == 1]] == [
        "01-27", "01-28", "01-29", "02-01", "02-24", "02-25", "02-26", "03-01"]
    net = backtest(close, weight, 0)["net"]
    assert [f"{d:%m-%d}" for d in net.index[net == 1]] == [
        "01-29", "02-01", "02-02", "02-03", "02-26", "03-01", "03-02", "03-03"]
    assert (net[net != 1] == 0).all()


def test_turn_of_the_month_in_a_month_of_two_trading_days():
    # Made-up calendar. Windows overlap: 31 May to 5 July is held throughout.
    days = pd.DatetimeIndex(["2001-05-29", "2001-05-30", "2001-05-31", "2001-06-28",
                             "2001-06-29", "2001-07-02", "2001-07-03", "2001-07-05",
                             "2001-07-06", "2001-07-09"])
    held = backtest(pd.Series(1.0, index=days), turn_of_month_weight(days), 0)["held"]
    assert held.tolist() == [1, 1, 1, 1, 1, 1, 0, 0]


@pytest.mark.parametrize("last, final_day_held", [
    ("1999-02-25", 0),  # Thursday: Friday the 26th is still to come
    ("1999-02-26", 1),  # Friday: the next weekday is in March
    ("1999-02-17", 0),
])
def test_a_file_ending_mid_month_does_not_end_on_a_month_end(last, final_day_held):
    days = EARLY_1999[EARLY_1999 <= last]
    held = backtest(pd.Series(1.0, index=days), turn_of_month_weight(days), 0)["held"]
    assert held.iloc[-1] == final_day_held
    whole = backtest(pd.Series(1.0, index=EARLY_1999), turn_of_month_weight(EARLY_1999), 0)
    assert held.equals(whole["held"][:last])


def test_reversal_by_hand():
    close = pd.Series(
        [100, 110, 110, 110, 110, 99, 99, 108.9, 108.9, 108.9],
        index=pd.DatetimeIndex(["2001-03-01", "2001-03-02", "2001-03-05", "2001-03-06",
                                "2001-03-07", "2001-03-08", "2001-03-09", "2001-03-12",
                                "2001-03-13", "2001-03-14"]))
    # Returns:   2 Mar +10%, 8 Mar -10%, 12 Mar +10%, otherwise 0.
    # Score in tenths, newest return x4, then x3, x2, x1:
    #   7 Mar:  1x(+1)          = +1  flat (four returns now exist)
    #   8 Mar:  4x(-1)          = -4  long
    #   9 Mar:  3x(-1)          = -3  long
    #  12 Mar:  4x(+1) + 2x(-1) = +2  flat
    #  13 Mar:  3x(+1) + 1x(-1) = +2  flat
    #  14 Mar:  2x(+1)          = +2  flat
    weight = reversal_weight(close)
    assert weight.first_valid_index() == pd.Timestamp("2001-03-07")
    assert weight.dropna().tolist() == [0, 1, 1, 0, 0, 0]
    # Long decided at the close of 8 March, bought at the close of the 9th,
    # so it earns the +10% of 12 March and misses the fall that set it off.
    net = backtest(close, weight, 0)["net"]
    assert net.to_dict() == pytest.approx({
        pd.Timestamp("2001-03-09"): 0, pd.Timestamp("2001-03-12"): 0.1,
        pd.Timestamp("2001-03-13"): 0, pd.Timestamp("2001-03-14"): 0})


def test_reversal_weights_are_4_3_2_1():
    # A rise of 4% some days back is balanced by a newest return of -(its weight)%:
    # with weight 3, 3 x 4 = 4 x 3. A slightly larger fall means long, a smaller one flat.
    for age, weight in [(1, 3), (2, 2), (3, 1)]:
        for fall, expected in [(1.01 * weight, 1), (0.99 * weight, 0)]:
            returns = np.zeros(4)
            returns[3 - age], returns[3] = 0.04, -fall / 100
            close = series(np.cumprod([1, *(1 + returns)]))
            assert reversal_weight(close).iloc[-1] == expected
    # A return five days back no longer counts.
    assert reversal_weight(series([100, 99, 99, 99, 99, 99])).iloc[4:].tolist() == [1, 0]


def test_volatility_weight_by_hand():
    # Returns of +4% and -4% in turn. Any four of them have mean 0 and sample
    # deviation sqrt(4 x 0.04^2 / 3) = 0.0461880, times sqrt(252) = 0.733212 a year.
    # A 10% target gives 0.1 / 0.733212 = 0.136386.
    days = pd.bdate_range("2001-01-26", "2001-02-28")  # 1 February is the fifth day
    moves = np.resize([0.04, -0.04], len(days) - 1)
    weight = monthly_volatility_weight(pd.Series(np.cumprod([1, *(1 + moves)]), days), 0.10, 4)
    assert weight.first_valid_index() == pd.Timestamp("2001-02-01")
    assert weight["2001-02-01"] == pytest.approx(0.136386, abs=1e-6)
    # A fifth of the moves has a fifth of the volatility: 0.1 / 0.146642 = 0.681931.
    calmer = monthly_volatility_weight(
        pd.Series(np.cumprod([1, *(1 + moves / 5)]), days), 0.10, 4)
    assert calmer["2001-02-01"] == pytest.approx(0.681931, abs=1e-6)


def test_volatility_weight_is_capped_and_held_for_the_month():
    # Moves of 0.1% in January, 4% in February and 1% in March, up and down in turn.
    days = pd.bdate_range("2001-01-01", "2001-04-30")
    size = pd.Series(days.month, days).map({1: 0.001, 2: 0.04, 3: 0.01, 4: 0.01})
    moves = size * np.resize([1, -1], len(days))
    weight = monthly_volatility_weight((1 + moves).cumprod(), 0.10, 21).dropna()
    # 1 February: 21 January returns, one February return, so 4% once and 0.1% otherwise.
    window = moves[:"2001-02-01"].tail(21)
    assert weight["2001-02-01"] == pytest.approx(0.1 / (window.std() * 252 ** 0.5))
    assert weight["2001-02-01"] < 1
    # Nothing changes inside a month, though volatility does.
    by_month = weight.groupby(weight.index.month)
    assert (by_month.nunique() == 1).all() and list(by_month.groups) == [2, 3, 4]
    # 2 April: 21 returns of +1% or -1%, 11 of one sign. Their squared deviations sum to
    # 0.0021 - 0.01^2 / 21, so the deviation is 0.0102353 and the weight 0.1 / 0.162480.
    assert weight["2001-04-02"] == pytest.approx(0.615459, abs=1e-5)
    assert weight["2001-03-01"] < 0.2
    # Calm markets would need more than 1, which the cap forbids.
    calm = monthly_volatility_weight((1 + moves / 100).cumprod(), 0.10, 21).dropna()
    assert (calm == 1).all()


def test_volatility_decision_is_traded_one_close_later():
    # The index swings by 4% a day in December and 2% from January to 1 February (a
    # Thursday). It is unchanged on the 2nd and gains 50% on the 5th and on the 6th.
    days = pd.bdate_range("2000-12-20", "2001-02-07")
    moves = pd.Series(np.resize([0.04, -0.04], len(days)), days)
    moves["2001-01-01":] /= 2
    moves["2001-02-02":] = [0, 0.5, 0.5, 0]
    weight = monthly_volatility_weight((1 + moves).cumprod(), 0.10, 5)
    old, new = weight["2001-01-31"], weight["2001-02-01"]
    assert old != new
    result = backtest((1 + moves).cumprod(), weight, 5)
    # Decided at the close of the 1st, traded at the close of the 2nd, so the
    # return of the 2nd still has the old weight and that of the 5th the new one.
    assert result["held"]["2001-02-01":].tolist() == [old, old, new, new, new]
    assert result["turnover"]["2001-02-01":].tolist() == pytest.approx([0, 0, abs(new - old), 0, 0])
    assert result["net"]["2001-02-05"] == pytest.approx(new * 0.5 - abs(new - old) * 5 / 1e4)


@pytest.mark.parametrize("t", [230, 300, 420, 480])
def test_later_prices_do_not_change_earlier_volatility_weights(t):
    close = load_close(EXCERPT)
    changed = close.copy()
    changed.iloc[t + 1:] *= np.where(np.arange(len(close) - t - 1) % 2, 0.2, 5.0)
    before, after = (rule_weights(prices)["vol_target"] for prices in (close, changed))
    pd.testing.assert_series_equal(before.iloc[:t + 1], after.iloc[:t + 1], check_exact=True)
    assert not before.iloc[t + 1:].equals(after.iloc[t + 1:])
    assert before.dropna().nunique() > 5


def test_omitted_drift_cost_by_hand():
    # Half in the index, +20% then -10%, then a sale down to 0.2.
    close = series([100, 100, 120, 108, 108])
    weight = series([0.5, 0.5, 0.2, 0.2, 0.2])
    # After +20%: 0.5 x 1.2 / 1.1 = 0.545455. Back to 0.5 needs 0.045455; charged 0.
    # After -10%: 0.5 x 0.9 / 0.95 = 0.473684. Down to 0.2 needs 0.273684; charged 0.3.
    # Omitted: 0.0454545 - 0.0263158 = 0.0191388 of wealth, over 3 of 252 days, at 10 bps.
    result = backtest(close, weight, 10)
    assert result["held"].tolist() == [0.5, 0.5, 0.2]
    assert omitted_drift_cost(close, result, 10) == pytest.approx(
        0.0191388 * 0.001 * 252 / 3, abs=1e-8)
    # All or nothing never drifts.
    full = backtest(close, series([1, 1, 0, 0, 0]), 10)
    assert omitted_drift_cost(close, full, 10) == pytest.approx(0, abs=1e-15)


def test_break_even_cost_by_hand():
    # The rule makes three trades (buy, sell, buy), each at full cost, and earns
    # 10% on the last day only. Holding half throughout earns 5% then and pays
    # half the cost once.
    close = series([100, 100, 100, 100, 110])
    rule, half = series([1, 0, 1, 1, 1]), series([0.5] * 5)
    cost = break_even_bps(close, rule, half, "return")
    c = cost / 1e4
    assert (1 - c) * (1 - c) * (1.1 - c) == pytest.approx((1 - c / 2) * 1.05, abs=1e-7)
    assert 0 < cost < 1000
    assert break_even_bps(close, half, rule, "return") is None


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


CASH_DAYS = pd.DatetimeIndex(["2000-01-31", "2000-02-01", "2000-02-02", "2000-02-03",
                              "2000-02-04", "2000-03-01"])


def monthly_rates(rates):
    return pd.Series(rates, pd.period_range("2000-01", periods=len(rates), freq="M"), dtype=float)


def test_monthly_cash_rate_is_spread_over_the_days_of_its_month():
    # January has one trading day here, February four: 1.001^4 - 1 = 0.4006004001%.
    # March has no rate, so its day is left out.
    daily = daily_cash_rate(monthly_rates([0.005, 0.004006004001]), CASH_DAYS)
    assert list(daily.index) == list(CASH_DAYS[:5])
    assert daily.tolist() == pytest.approx([0.005, 0.001, 0.001, 0.001, 0.001], abs=1e-12)


def test_a_month_without_a_rate_is_refused_before_the_last_one():
    with pytest.raises(ValueError, match="no cash rate"):
        daily_cash_rate(monthly_rates([0.005, np.nan, 0.002]), CASH_DAYS)
    with pytest.raises(ValueError, match="no cash rate"):
        daily_cash_rate(monthly_rates([0.005])[:0], CASH_DAYS)


def test_return_over_cash_by_hand():
    # The prices and weights of test_hand_worked_example, at 10 bps. The results start on
    # 2 February, inside a month, and that month's rate is still spread over its four days.
    close = pd.Series([100, 100, 110, 99, 108.9, 108.9], CASH_DAYS)
    weight = pd.Series([0.5, 1, 0, 0, 1, 1], CASH_DAYS)
    result = backtest(close, weight, cost_bps=10)
    cash = daily_cash_rate(monthly_rates([0.005, 0.004006004001]), CASH_DAYS)
    over = over_cash(result, cash)
    # 2 Feb: 0.5 x (10% - 0.1%)  - 0.0005 =  0.0490
    # 3 Feb: 1 x (-10% - 0.1%)   - 0.0005 = -0.1015
    # 4 Feb: 0                   - 0.0010 = -0.0010
    assert list(over.index) == list(CASH_DAYS[2:5])
    assert over["net"].tolist() == pytest.approx([0.0490, -0.1015, -0.0010])
    # The same as cash on the uninvested part, minus the cash rate on the whole account.
    # 2 Feb: 0.5 x 10% + 0.5 x 0.1% - 0.0005 - 0.1%, and so on.
    index, held, cost, rate = np.array([0.1, -0.1, 0.1]), np.array([0.5, 1, 0]), over["cost"], 0.001
    assert over["net"].tolist() == pytest.approx(
        (held * index + (1 - held) * rate - cost - rate).tolist())
    # Weights, trades and costs do not change, and neither does the input.
    pd.testing.assert_frame_equal(over.drop(columns="net"), result.loc[over.index].drop(columns="net"))
    assert result["net"].iloc[0] == pytest.approx(0.0495)


def test_restoring_yield_by_substitution():
    close = load_close(EXCERPT)
    rule, half = trial_weights(close)["reversal"], pd.Series(0.5, close.index)
    a, b = (backtest(close, weight, 5).iloc[250:] for weight in (rule, half))
    target = metrics(a)["sharpe"] - metrics(b)["sharpe"]
    cash = pd.Series(0.03 / 252, close.index)
    over = [over_cash(result, cash) for result in (a, b)]
    found = restoring_yield(*over, target)
    paid = [add_dividends(result, found) for result in over]
    assert metrics(paid[0])["sharpe"] - metrics(paid[1])["sharpe"] == pytest.approx(target, abs=1e-6)
    # A steady rate is undone by a dividend yield of the same size.
    assert found == pytest.approx(0.03, abs=1e-6)
    # By hand: a yield of 2.52% adds 0.01% a day, times the weight held.
    assert (add_dividends(b, 0.0252)["net"] - b["net"]).tolist() == pytest.approx([0.00005] * len(b))
    with pytest.raises(ValueError, match="no yield"):
        restoring_yield(*over, 100)
