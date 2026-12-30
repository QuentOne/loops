"""Signal, execution, costs and performance measures.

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


def sharpe_difference_t(a, b):
    """t-statistic of Sharpe(a) - Sharpe(b) on the same days (Jobson-Korkie-Memmel).

    Assumes independent, normal days; real returns have fatter tails and
    clustered volatility, so read it as a rough guide.
    """
    x, y, rho = a.mean() / a.std(), b.mean() / b.std(), a.corr(b)
    variance = 2 - 2 * rho + (x**2 + y**2 - 2 * x * y * rho**2) / 2
    return (x - y) / np.sqrt(variance / len(a))
