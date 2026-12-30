"""How much of a result could be luck: bootstrap intervals and trial corrections.

The settings were fixed before the first run and are not tuned.
"""
from math import e, sqrt
from statistics import NormalDist

import numpy as np

from lab.engine import DAYS_PER_YEAR

BLOCK_DAYS = 21
OTHER_BLOCK_DAYS = [5, 63]  # sensitivities
DRAWS = 10_000
SEED = 20181231
ALPHA = 0.05
EULER_GAMMA = 0.5772156649015329


def sharpe_gap_draws(a, b, block, draws=DRAWS, seed=SEED):
    """Annual Sharpe(a) - Sharpe(b) in each paired circular block resample.

    A resample joins random blocks of consecutive days, the last one cut short,
    until it has as many days as the data. The end of the data runs on into its
    start. Both series take the same blocks, so days stay paired. Raises if a return is
    not finite, or if a series does not vary within some resample, because it has no
    Sharpe ratio there.
    """
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    days = len(a)
    if len(b) != days or not 1 <= block <= days:
        raise ValueError("needs two series of equal length and a block that fits")
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        raise ValueError("returns must be finite: found NaN or infinity")
    blocks = -(-days // block)  # rounded up
    last = days - (blocks - 1) * block
    columns = np.column_stack([a, a**2, b, b**2])
    running = np.vstack([np.zeros(4), np.cumsum(np.vstack([columns, columns[:block]]), axis=0)])
    # Sums over the block that starts on each day: whole, and cut short.
    whole = running[block:block + days] - running[:days]
    short = running[last:last + days] - running[:days]

    rng, gaps = np.random.default_rng(seed), []
    for done in range(0, draws, 500):  # in batches, to keep memory small
        starts = rng.integers(days, size=(min(500, draws - done), blocks))
        sums = short[starts[:, -1]]
        for column in range(4):
            sums[:, column] += whole[:, column][starts[:, :-1]].sum(axis=1)

        def sharpe(total, squares, scale):
            spread = squares - total**2 / days
            # Not compared with 0: rounding leaves a trace, tiny next to all squares.
            if (spread <= 1e-10 * scale).any():
                raise ValueError("zero variance in a resample, so its Sharpe ratio is undefined")
            return total / days / np.sqrt(spread / (days - 1))

        gaps.append(sharpe(sums[:, 0], sums[:, 1], running[days, 1])
                    - sharpe(sums[:, 2], sums[:, 3], running[days, 3]))
    return np.concatenate(gaps) * sqrt(DAYS_PER_YEAR)


def percentile_interval(values, alpha):
    """The middle 1 - alpha of the values."""
    low, high = np.quantile(values, [alpha / 2, 1 - alpha / 2])
    return float(low), float(high)


def luck_hurdle(daily_sharpes, trials):
    """Expected best daily Sharpe among this many trials without skill (SR0).

    The spread of luck is taken from the trials' own Sharpe ratios.
    """
    if trials < 2 or len(daily_sharpes) != trials:
        raise ValueError("needs the Sharpe ratio of every trial, and at least two")
    normal = NormalDist()
    best = ((1 - EULER_GAMMA) * normal.inv_cdf(1 - 1 / trials)
            + EULER_GAMMA * normal.inv_cdf(1 - 1 / (trials * e)))
    return float(np.std(daily_sharpes, ddof=1)) * best


def daily_shape(returns):
    """Daily Sharpe (not annualised), skewness and raw kurtosis (normal = 3)."""
    x = np.asarray(returns, dtype=float)
    z = (x - x.mean()) / x.std()
    return float(x.mean() / x.std(ddof=1)), float((z**3).mean()), float((z**4).mean())


def deflated_sharpe(sharpe, hurdle, days, skew, kurtosis):
    """Deflated Sharpe Ratio. All inputs are in daily units; kurtosis is raw."""
    spread = sqrt(1 - skew * sharpe + (kurtosis - 1) / 4 * sharpe**2)
    return NormalDist().cdf((sharpe - hurdle) * sqrt(days - 1) / spread)
