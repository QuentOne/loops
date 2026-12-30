"""Signals, execution, costs and performance measures.

Timing: a weight decided at close t is traded at close t+1 and earns the return
from close t+1 to close t+2.
"""
import numpy as np
import pandas as pd

EXECUTION_LAG = 1  # closes between the decision and the trade
DAYS_PER_YEAR = 252


def sma_weight(close, window):
    """1 when the close is above its trailing mean (today included), else 0.

    NaN until `window` closes exist.
    """
    mean = close.rolling(window).mean()
    return (close > mean).astype(float).where(mean.notna())


def turn_of_month_weight(days):
    """1 when the day two trading days ahead is in the turn-of-the-month window.

    The window is the last trading day of a month and the first three of the
    next. Prices are not used. The dates ahead stand in for the exchange
    calendar, which is public in advance; they also reflect unscheduled closings
    (29-30 October 2012), which nobody knew in advance. Past the end of the file weekdays
    stand in for it, so a file that ends mid-month does not end on a month end.
    """
    lag = EXECUTION_LAG + 1
    calendar = days.append(pd.bdate_range(days[-1] + pd.Timedelta(days=1), periods=lag + 1))
    month = calendar.year * 12 + calendar.month
    month_end = pd.Series(month[1:] != month[:-1], index=calendar[:-1], dtype=float)
    in_window = month_end.rolling(4, min_periods=1).max()  # a month end and three days on
    return in_window.shift(-lag).loc[days]


def reversal_weight(close):
    """1 when the last four daily returns, weighted 4-3-2-1, sum to less than 0.

    The newest return, known at the deciding close, has weight 4. NaN until
    four returns exist.
    """
    returns = close.pct_change()
    score = sum((4 - age) * returns.shift(age) for age in range(4))
    return (score < 0).astype(float).where(score.notna())


def monthly_volatility_weight(close, target, window):
    """min(1, target / volatility), set on each month's first trading day and held.

    Volatility is the sample standard deviation of the last `window` daily returns,
    today's included, times sqrt(252). The first trading day is recognised at its own
    close, from the month of the day before, so no coming date is needed. NaN until
    the first such day with `window` returns behind it.
    """
    volatility = close.pct_change().rolling(window).std() * np.sqrt(DAYS_PER_YEAR)
    month = pd.Series(close.index.year * 12 + close.index.month, close.index)
    first_day = month.diff() > 0
    return (target / volatility).clip(upper=1.0).where(first_day).ffill()


def equal_weight_average(weights):
    """Plain average of several rules' weights at each close.

    Traded as one account, so opposite trades of the rules net before any cost. NaN
    while any rule is NaN.
    """
    weights = list(weights)
    return sum(weights) / len(weights)


def backtest(close, weight, cost_bps):
    """Daily results from the first day a decided weight can earn a return.

    `weight` is indexed by decision day and may be NaN only during warm-up.
    Each row is the day ending at that close. The trade made at the previous
    close is charged to it, including the first purchase out of cash. Cash
    earns zero.
    """
    decided = weight.loc[weight.first_valid_index():]
    if not weight.index.equals(close.index) or decided.isna().any():
        raise ValueError("weights must cover every close after the warm-up")
    held = weight.shift(EXECUTION_LAG + 1).dropna()
    out = pd.DataFrame({"held": held})
    out["turnover"] = held.diff().fillna(held).abs()
    out["cost"] = out["turnover"] * cost_bps / 1e4
    out["net"] = held * close.pct_change()[held.index] - out["cost"]
    return out


def daily_cash_rate(monthly, days):
    """Each day's share of its month's cash rate, up to the last month that has one.

    `days` are all trading days of the price file, so that a month is spread over all of
    its days, not only those in the sample. The shares are equal and compound to the
    month's rate. The first day of a month carries a share, as its return runs from the last
    close of the month before.
    """
    month = pd.Series(days.to_period("M"), days)
    length = month.groupby(month).transform("size")
    daily = (1 + month.map(monthly)) ** (1 / length) - 1
    daily = daily.loc[:daily.last_valid_index()]
    if daily.empty or daily.isna().any():
        raise ValueError("a month before the last one has no cash rate")
    return daily.rename("cash")


def over_cash(result, cash):
    """The `backtest` days that have a cash rate, with `net` measured over that rate.

    net = held x (index return - cash) - cost. The uninvested part earns the rate, which is
    then subtracted from the whole account: held x index + (1 - held) x cash - cost - cash.
    """
    days = result.index.intersection(cash.index)
    result = result.loc[days]
    return result.assign(net=result["net"] - result["held"] * cash[days])


def add_dividends(result, annual_yield):
    """Raise `net` by a made-up steady dividend: annual_yield / 252 a day on the held part."""
    return result.assign(net=result["net"] + result["held"] * annual_yield / DAYS_PER_YEAR)


def restoring_yield(rule, benchmark, target):
    """The steady annual dividend yield at which the Sharpe gap of two results is `target`.

    Arithmetic, not data. Searched between 0% and 20% a year.
    """
    def miss(annual_yield):
        a, b = (metrics(add_dividends(result, annual_yield))["sharpe"]
                for result in (rule, benchmark))
        return a - b - target

    low, high = 0.0, 0.20
    start = np.sign(miss(low))
    if start * miss(high) >= 0:
        raise ValueError("no yield between 0% and 20% brings the gap to the target")
    while high - low > 1e-10:
        middle = (low + high) / 2
        low, high = (middle, high) if np.sign(miss(middle)) == start else (low, middle)
    return low


def omitted_drift_cost(close, result, cost_bps):
    """Yearly cost, missing from `net`, of keeping the weights `backtest` assumes.

    A weight w held over an index return r ends the day at w(1 + r) / (1 + wr). The
    next trade starts there, not at w as `backtest` charges it. This is the cost of
    the trades really needed minus the cost charged. An estimate: it ignores the
    small effect of the costs themselves on the weights.
    """
    held = result["held"]
    move = close.pct_change()[held.index]
    drifted = held * (1 + move) / (1 + held * move)
    needed = (held - drifted.shift()).abs().iloc[1:]
    omitted = needed.sum() - result["turnover"].iloc[1:].sum()
    return omitted * cost_bps / 1e4 / (len(held) / DAYS_PER_YEAR)


def wealth(net):
    return (1 + net).cumprod()


def metrics(result):
    """Annualised measures. Sharpe is raw mean over raw deviation (cash = 0)."""
    net, years = result["net"], len(result) / DAYS_PER_YEAR
    path = wealth(net)
    peak = path.cummax().clip(lower=1.0)  # the starting value is 1
    return {
        "return": path.iloc[-1] ** (1 / years) - 1,
        "volatility": net.std() * np.sqrt(DAYS_PER_YEAR),
        "sharpe": net.mean() / net.std() * np.sqrt(DAYS_PER_YEAR),
        "max_drawdown": (path / peak - 1).min(),
        "turnover": result["turnover"].sum() / years,
        "cost": result["cost"].sum() / years,
        "exposure": result["held"].mean(),
    }


def break_even_bps(close, rule, benchmark, measure):
    """Cost at which the rule's return (or Sharpe) falls to the benchmark's.

    Both pay the same cost. None if the rule is not ahead even at zero cost.
    """
    def lead(bps):
        return (metrics(backtest(close, rule, bps))[measure]
                - metrics(backtest(close, benchmark, bps))[measure])

    low, high = 0.0, 1000.0
    if lead(low) <= 0:
        return None
    if lead(high) > 0:
        raise ValueError(f"the rule is still ahead at {high:.0f} bps")
    while high - low > 1e-4:
        middle = (low + high) / 2
        low, high = (middle, high) if lead(middle) > 0 else (low, middle)
    return low


def sharpe_difference_t(a, b):
    """t-statistic of Sharpe(a) - Sharpe(b) on the same days (Jobson-Korkie-Memmel).

    Assumes independent, normal days; real returns have fatter tails and
    clustered volatility, so read it as a rough guide.
    """
    x, y, rho = a.mean() / a.std(), b.mean() / b.std(), a.corr(b)
    variance = 2 - 2 * rho + (x**2 + y**2 - 2 * x * y * rho**2) / 2
    return (x - y) / np.sqrt(variance / len(a))
