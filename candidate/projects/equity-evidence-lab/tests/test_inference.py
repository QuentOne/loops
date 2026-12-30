"""The bootstrap and the trial corrections, checked on made-up data only."""
import json
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd
import pytest

import run
from lab import ledger
from lab.data import load_cash_rate, load_close
from lab.inference import (daily_shape, deflated_sharpe, luck_hurdle, percentile_interval,
                           sharpe_gap_draws)

EXCERPT = Path(__file__).parent / "data" / "sp500_1990_1991.csv"


@pytest.fixture
def market():
    """Made-up daily returns."""
    return np.random.default_rng(1).normal(0.0004, 0.01, 1000)


def slow_draws(a, b, block, draws, seed):
    """The same resamples, built day by day instead of from running sums."""
    days = len(a)
    blocks = int(np.ceil(days / block))
    gaps = []
    for starts in np.random.default_rng(seed).integers(days, size=(draws, blocks)):
        picked = np.concatenate([np.arange(s, s + block) % days for s in starts])[:days]
        x, y = a[picked], b[picked]
        gaps.append(x.mean() / x.std(ddof=1) - y.mean() / y.std(ddof=1))
    return np.array(gaps) * 252 ** 0.5


@pytest.mark.parametrize("block", [1, 5, 21, 63, 100])
def test_bootstrap_takes_the_same_circular_blocks_for_both_series(market, block):
    # 1,000 days is not a multiple of 21 or 63, so the last block is cut short.
    other = np.random.default_rng(2).normal(0.0002, 0.02, 1000)
    fast = sharpe_gap_draws(market, other, block, draws=40, seed=3)
    assert fast == pytest.approx(slow_draws(market, other, block, 40, 3), abs=1e-9)


def test_identical_series_give_exactly_zero(market):
    draws = sharpe_gap_draws(market, market.copy(), 21, draws=2000)
    assert (draws == 0).all()
    assert percentile_interval(draws, 0.05) == (0, 0)


@pytest.mark.parametrize("flat", [
    np.zeros(1000), np.full(1000, 0.0003),
    # Varies as a whole, but many resamples of 5 blocks miss the one odd day.
    np.r_[np.zeros(999), 0.01], np.r_[np.full(999, 0.0003), 0.01]])
def test_a_resample_without_variance_is_a_clear_error(market, flat):
    for pair in [(market, flat), (flat, market)]:
        with pytest.raises(ValueError, match="zero variance"):
            sharpe_gap_draws(*pair, 200, draws=500)


def test_the_zero_variance_check_allows_for_rounding_only():
    # A constant return that is not exact in binary leaves a trace of variance, above or
    # below zero. One resample at a time, so that each trace has to be caught by itself:
    # a comparison with exactly zero would miss those above.
    flat, other = np.full(1000, 0.001), np.random.default_rng(8).normal(0, 0.01, 1000)
    for seed in range(20):
        with pytest.raises(ValueError, match="zero variance"):
            sharpe_gap_draws(flat, other, 200, draws=1, seed=seed)
    # Variance that is real but small passes: a wobble of a thousandth of the mean.
    calm = 0.01 * (1 + 0.001 * np.resize([1, -1], 1000))
    draws = sharpe_gap_draws(calm, other, 200, draws=50)
    assert np.isfinite(draws).all() and (draws > 1000).all()


@pytest.mark.parametrize("bad", [np.nan, np.inf, -np.inf])
def test_a_return_that_is_not_finite_is_a_clear_error(market, bad):
    broken = market.copy()
    broken[500] = bad
    for pair in [(market, broken), (broken, market)]:
        with pytest.raises(ValueError, match="must be finite"):
            sharpe_gap_draws(*pair, 21, draws=500)


def test_a_planted_gap_gives_an_interval_above_zero(market):
    # Same noise, plus 0.05% a day: about 0.8 more annual Sharpe on every draw.
    draws = sharpe_gap_draws(market + 0.0005, market, 21, draws=2000)
    low, high = percentile_interval(draws, 0.05 / 3)
    planted = 0.0005 / market.std(ddof=1) * 252 ** 0.5
    assert 0.5 < low < planted < high < 1.1
    # Unpaired days would add the market's own noise and hide a gap this size.
    shuffled = np.random.default_rng(4).permutation(market)
    assert percentile_interval(sharpe_gap_draws(shuffled + 0.0005, market, 21, 2000), 0.05)[0] < 0


def test_bootstrap_is_reproducible_from_its_seed(market):
    first = sharpe_gap_draws(market, market[::-1], 21, draws=700)
    assert len(first) == 700
    assert (first == sharpe_gap_draws(market, market[::-1], 21, draws=700)).all()
    assert not (first == sharpe_gap_draws(market, market[::-1], 21, draws=700, seed=5)).any()


def test_interval_covers_the_truth_about_as_often_as_it_says():
    # Made-up pairs with a true gap of zero. 95% intervals should hold it in
    # roughly 95% of 300 worlds; the allowance is over three standard errors.
    rng, covered = np.random.default_rng(6), 0
    for _ in range(300):
        common = rng.normal(0.0004, 0.01, 750)
        low, high = percentile_interval(sharpe_gap_draws(
            common + rng.normal(0, 0.005, 750), common + rng.normal(0, 0.005, 750), 5, 500), 0.05)
        covered += low <= 0 <= high
    assert 0.90 <= covered / 300 <= 0.99


def test_deflated_sharpe_worked_example():
    # Made-up daily Sharpe ratios of three trials: mean 0.02,
    # V = (0.02^2 + 0 + 0.02^2) / 2 = 0.0004, sqrt(V) = 0.02.
    #   Phi^-1(1 - 1/3)     = Phi^-1(0.666667) = 0.430727
    #   Phi^-1(1 - 1/(3 e)) = Phi^-1(0.877374) = 1.161957
    #   best = 0.422784 x 0.430727 + 0.577216 x 1.161957 = 0.852804
    #   SR0  = 0.02 x 0.852804 = 0.017056
    sharpes = [0.0, 0.02, 0.04]
    hurdle = luck_hurdle(sharpes, 3)
    assert NormalDist().inv_cdf(2 / 3) == pytest.approx(0.430727, abs=1e-6)
    assert NormalDist().inv_cdf(0.877374) == pytest.approx(1.161957, abs=1e-5)
    assert hurdle == pytest.approx(0.017056, abs=1e-6)
    # The third trial, over 2,501 days, with skewness -0.5 and raw kurtosis 9:
    #   root = sqrt(1 + 0.5 x 0.04 + 8/4 x 0.04^2) = sqrt(1.0232) = 1.011533
    #   z    = (0.04 - 0.017056) x sqrt(2500) / 1.011533 = 1.134115
    #   DSR  = Phi(1.134115) = 0.871627
    assert deflated_sharpe(0.04, hurdle, 2501, -0.5, 9) == pytest.approx(0.871627, abs=1e-5)
    # A trial exactly at the hurdle gets one half, whatever its shape.
    assert deflated_sharpe(hurdle, hurdle, 2501, -0.5, 9) == 0.5


def test_daily_shape_by_hand():
    # Mean 1; deviations -1, -1, -1, 3. Sample variance 12/3 = 4, so Sharpe = 1/2.
    # Second moment 12/4 = 3, third (27 - 3)/4 = 6, fourth (81 + 3)/4 = 21:
    # skewness 6 / 3^1.5 = 1.154701, raw kurtosis 21 / 9 = 2.333333.
    assert daily_shape([0, 0, 0, 4]) == pytest.approx((0.5, 1.154701, 2.333333), abs=1e-6)
    # Raw kurtosis: a normal sample is near 3, not 0.
    assert daily_shape(np.random.default_rng(7).normal(size=100_000))[2] == pytest.approx(3, abs=0.1)


def test_more_trials_raise_the_hurdle_and_none_may_be_missing():
    three, six = [0.0, 0.02, 0.04], [0.0, 0.02, 0.04] * 2
    # The larger set has a smaller sample deviation, and still a higher hurdle.
    assert np.std(six, ddof=1) < np.std(three, ddof=1)
    assert luck_hurdle(six, 6) > luck_hurdle(three, 3)
    for sharpes, trials in [(three, 4), ([0.02], 1)]:
        with pytest.raises(ValueError):
            luck_hurdle(sharpes, trials)


def test_the_correction_uses_active_net_returns_of_every_trial():
    runs = run.evaluate(load_close(EXCERPT))
    found = run.inference(runs, 5)["deflated_sharpe"]
    active = pd.DataFrame({name: runs[name, 5]["net"] - runs[constant, 5]["net"]
                           for name, constant in run.CONSTANT_OF.items()})
    sharpes = active.mean() / active.std()  # daily, not annualised
    hurdle = luck_hurdle(sharpes, 5)
    assert found["days"] == len(active)
    assert found["daily_sharpe_deviation"] == pytest.approx(sharpes.std(), abs=1e-6)
    assert found["daily_hurdle"] == pytest.approx(hurdle, abs=1e-6)
    for name, row in found["rules"].items():
        assert row["daily_active_sharpe"] == pytest.approx(sharpes[name], abs=1e-6)
        # pandas gives excess kurtosis with small-sample factors, hence the allowance.
        assert row["kurtosis"] == pytest.approx(active[name].kurt() + 3, rel=0.03)
        assert row["skew"] == pytest.approx(active[name].skew(), rel=0.02)
        assert row["deflated"] == pytest.approx(deflated_sharpe(
            sharpes[name], hurdle, len(active), row["skew"], row["kurtosis"]), abs=2e-4)


def test_an_added_ledger_trial_widens_the_correction(tmp_path, monkeypatch):
    # The real pipeline on the short excerpt. The extra trial is made up.
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(run, "raw_path", lambda name: EXCERPT)
    monkeypatch.setattr(run, "load_raw", lambda name: (
        load_cash_rate(EXCERPT.with_name("rf_1990_1991.csv")) if name == "french"
        else load_close(EXCERPT)))

    def facts():
        run.main()
        return json.loads((run.RESULTS / "facts.json").read_text())

    before = facts()
    ledger.register(run.RESULTS / "ledger.csv", role="benchmark", rule="made up", parameters="",
                    data="", sample_start="", sample_end="", execution_lag=1)
    assert facts() == before  # a benchmark is not a trial
    ledger.register(run.RESULTS / "ledger.csv", role="trial", rule="made up", parameters="",
                    data="", sample_start="", sample_end="", execution_lag=1)
    after = facts()
    was, now = before["sharpe_gap_bootstrap"], after["sharpe_gap_bootstrap"]
    assert (was["trials"], now["trials"]) == (5, 6)
    for name in run.CONSTANT_OF:
        assert list(was["rules"][name]["intervals"]) == ["21", "5", "63"]
        for block, old in was["rules"][name]["intervals"].items():
            new = now["rules"][name]["intervals"][block]
            assert new["single"] == old["single"]
            assert new["bonferroni"][0] < old["bonferroni"][0] < old["single"][0]
            assert new["bonferroni"][1] > old["bonferroni"][1] > old["single"][1]
    # The made-up trial has no returns here, so no deflated ratio is reported.
    assert all(row["deflated"] is not None for row in before["deflated_sharpe"]["rules"].values())
    assert all(row["deflated"] is None for row in after["deflated_sharpe"]["rules"].values())
