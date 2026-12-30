"""Rebuild every committed result: python3 run.py

Downloads the data if needed, runs the four fixed rules, their equal-weight combination
and the comparisons, and rewrites everything in results/, including the numbers used by the slides.
"""
import hashlib
import json
from itertools import combinations
from pathlib import Path

import pandas as pd

from fetch_data import fetch
from lab import ledger
from lab.data import DEV_END, SOURCES, load_raw, raw_path, reconcile
from lab.engine import (DAYS_PER_YEAR, EXECUTION_LAG, backtest, break_even_bps,
                        daily_cash_rate, equal_weight_average, metrics,
                        monthly_volatility_weight, omitted_drift_cost, over_cash,
                        restoring_yield, reversal_weight, sharpe_difference_t, sma_weight,
                        turn_of_month_weight, wealth)
from lab.inference import (ALPHA, BLOCK_DAYS, DRAWS, OTHER_BLOCK_DAYS, SEED, daily_shape,
                           deflated_sharpe, luck_hurdle, percentile_interval, sharpe_gap_draws)
from lab.report import BASE_BPS, COMBINATION, CONSTANT_OF, RULES, render

RESULTS = Path(__file__).resolve().parent / "results"
WINDOW = 200  # fixed before the first run, not tuned
VOL_TARGET, VOL_WINDOW = 0.10, 21  # likewise: yearly volatility, daily returns
COSTS_BPS = [0, 5, 10, 20]


def rule_weights(close):
    """The four rules, one fixed variant each, from the end of the longest warm-up."""
    trend = sma_weight(close, WINDOW)
    started = trend.notna()
    return {
        "sma200": trend,
        "turn_of_month": turn_of_month_weight(close.index).where(started),
        "reversal": reversal_weight(close).where(started),
        "vol_target": monthly_volatility_weight(close, VOL_TARGET, VOL_WINDOW).where(started),
    }


def trial_weights(close):
    """The four rules, then the one combination: their plain average."""
    rules = rule_weights(close)
    return {**rules, COMBINATION: equal_weight_average(rules.values())}


def all_weights(close):
    """The trials, buy and hold, and constant exposure at each trial's own average."""
    rules = trial_weights(close)
    started = rules["sma200"].notna()
    weights = {"sma200": rules["sma200"], "buy_and_hold": started.astype(float).where(started)}
    for name, rule in rules.items():
        # Hindsight: this average is known only at the end of the sample.
        average = backtest(close, rule, 0)["held"].mean()
        weights[name] = rule
        weights[CONSTANT_OF[name]] = (started * average).where(started)
    return weights


def evaluate(close):
    """Backtest every rule and comparison over the same days."""
    return {(name, bps): backtest(close, weight, bps)
            for name, weight in all_weights(close).items() for bps in COSTS_BPS}


def break_even_costs(close):
    """For each rule, the cost at which it loses its lead over its constant exposure."""
    weights, costs = all_weights(close), {}
    for name, constant in CONSTANT_OF.items():
        costs[name] = {}
        for measure in ("return", "sharpe"):
            cost = break_even_bps(close, weights[name], weights[constant], measure)
            costs[name][measure] = None if cost is None else round(cost, 2)
    return costs


def drift_costs(close):
    """Omitted yearly cost, in bps, of holding each fractional weight against drift."""
    weights = all_weights(close)
    return {name: round(1e4 * omitted_drift_cost(
                close, backtest(close, weights[name], BASE_BPS), BASE_BPS), 2)
            for name in ["vol_target", COMBINATION, *CONSTANT_OF.values()]}


def combination_study(runs):
    """What combining does, from the active returns (a trial minus its constant).

    The combination holds the average of the rules' weights, and its constant the average
    of theirs. So before costs its active return is the average of theirs, and each rule's
    share of the mean adds up to one. No other combination is run.
    """
    def active(bps):
        return pd.DataFrame({name: runs[name, bps]["net"] - runs[constant, bps]["net"]
                             for name, constant in CONSTANT_OF.items()})

    def cost(name):
        return 1e4 * metrics(runs[name, BASE_BPS])["cost"]

    net, gross = active(BASE_BPS), active(0).mean()
    volatility = net.std() * DAYS_PER_YEAR ** 0.5
    shares = gross[RULES] / len(RULES) / gross[COMBINATION]
    average_cost = sum(cost(name) for name in RULES) / len(RULES)
    return {
        "active_correlation": {f"{a}, {b}": round(float(net[a].corr(net[b])), 4)
                               for a, b in combinations(RULES, 2)},
        "active_volatility": {name: round(float(volatility[name]), 6) for name in CONSTANT_OF},
        "average_rule_active_volatility": round(float(volatility[RULES].mean()), 6),
        "gross_active_mean_bps_a_year": {
            name: round(float(1e4 * DAYS_PER_YEAR * gross[name]), 2) for name in CONSTANT_OF},
        "share_of_gross_active_mean": {name: round(float(shares[name]), 4) for name in RULES},
        "average_rule_cost_bps_a_year": round(average_cost, 2),
        "cost_bps_a_year": round(cost(COMBINATION), 2),
        "cost_saved_by_netting_bps_a_year": round(average_cost - cost(COMBINATION), 2),
    }


def summarise(runs):
    """Performance table, sample facts and month-end wealth, all rounded."""
    performance = pd.DataFrame(
        [{"strategy": name, "cost_bps": bps, **metrics(result)}
         for (name, bps), result in runs.items()]).round(6)
    base = {name: result for (name, bps), result in runs.items() if bps == BASE_BPS}
    net = pd.DataFrame({name: result["net"] for name, result in base.items()})
    days = net.index
    facts = {
        "first_return_day": str(days[0].date()),
        "last_return_day": str(days[-1].date()),
        "return_days": len(days),
        "trades": {name: int((base[name]["turnover"] > 0).sum()) for name in CONSTANT_OF},
        "sharpe_gap_t": {name: round(float(sharpe_difference_t(net[name], net[constant])), 4)
                         for name, constant in CONSTANT_OF.items()},
        "daily_correlation": {f"{a}, {b}": round(float(net[a].corr(net[b])), 4)
                              for a, b in combinations(RULES, 2)},
        "combination": combination_study(runs),
    }
    curves = pd.DataFrame({name: wealth(result["net"]) for name, result in base.items()})
    curves = curves.groupby(curves.index.strftime("%Y-%m")).last().round(4)
    curves.insert(0, "year", [round(int(m[:4]) + int(m[5:]) / 12, 4) for m in curves.index])
    return performance, facts, curves.rename_axis("month")


def inference(runs, trials, blocks=(BLOCK_DAYS, *OTHER_BLOCK_DAYS)):
    """Sharpe gap intervals and Deflated Sharpe Ratios, corrected for `trials`.

    `trials` is the ledger's count. The deflated ratios are None if the ledger
    holds a trial that is not run here, since its Sharpe ratio is then missing.
    """
    net = {name: result["net"] for (name, bps), result in runs.items() if bps == BASE_BPS}
    gaps, shapes = {}, {}
    for name, constant in CONSTANT_OF.items():
        observed = metrics(runs[name, BASE_BPS])["sharpe"] - metrics(
            runs[constant, BASE_BPS])["sharpe"]
        gaps[name] = {"observed": round(float(observed), 4), "intervals": {}}
        for block in blocks:
            draws = sharpe_gap_draws(net[name], net[constant], block)
            gaps[name]["intervals"][str(block)] = {
                label: [round(end, 4) for end in percentile_interval(draws, alpha)]
                for label, alpha in [("single", ALPHA), ("bonferroni", ALPHA / trials)]}
        shapes[name] = daily_shape(net[name] - net[constant])

    sharpes = [shape[0] for shape in shapes.values()]
    complete = trials == len(sharpes)
    hurdle = luck_hurdle(sharpes, trials) if complete else None
    days = len(net["sma200"])
    return {
        "sharpe_gap_bootstrap": {"alpha": ALPHA, "trials": trials, "draws": DRAWS, "seed": SEED,
                                 "rules": gaps},
        "deflated_sharpe": {
            "trials": trials, "days": days,
            "daily_sharpe_deviation": round(float(pd.Series(sharpes).std()), 6),
            "daily_hurdle": round(hurdle, 6) if complete else None,
            "rules": {name: {
                "daily_active_sharpe": round(sharpe, 6), "skew": round(skew, 4),
                "kurtosis": round(kurtosis, 4),
                "deflated": round(deflated_sharpe(sharpe, hurdle, days, skew, kurtosis), 4)
                if complete else None} for name, (sharpe, skew, kurtosis) in shapes.items()}},
    }


def cash_study(runs, monthly, days, trials):
    """Every Sharpe gap over zero cash and over the cash rate, on the same days.

    A sensitivity of the recorded configurations: weights, exposures and costs are those of
    `runs`, and only the return subtracted changes. So the ledger gets no row, and `trials`
    is the count without this study. The days end with the last month that has a rate.
    `days` are all trading days of the price file.
    """
    cash = daily_cash_rate(monthly, days)
    base = {name: result for (name, bps), result in runs.items() if bps == BASE_BPS}
    versions = {
        "zero_cash": {name: result.loc[:cash.index[-1]] for name, result in base.items()},
        "cash_rate": {name: over_cash(result, cash) for name, result in base.items()}}
    used = cash[versions["zero_cash"]["sma200"].index]
    study = {
        "first_day": str(used.index[0].date()), "last_day": str(used.index[-1].date()),
        "days": len(used),
        # Simple: the average daily rate times 252, like the mean in a Sharpe ratio.
        "average_rate_a_year": round(float(used.mean() * DAYS_PER_YEAR), 6),
    }
    gaps = {}
    for version, results in versions.items():
        sharpe = {name: float(metrics(result)["sharpe"]) for name, result in results.items()}
        gaps[version] = {name: sharpe[name] - sharpe[constant]
                         for name, constant in CONSTANT_OF.items()}
        study[version] = {
            "sharpe": {name: round(value, 4) for name, value in sharpe.items()},
            **inference({(name, BASE_BPS): result for name, result in results.items()},
                        trials, [BLOCK_DAYS])}
    over = versions["cash_rate"]
    study["dividend_yield_restoring_zero_cash_gap"] = {
        name: round(restoring_yield(over[name], over[constant], gaps["zero_cash"][name]), 6)
        for name, constant in CONSTANT_OF.items()}
    return study


def main():
    for name in SOURCES:
        if not raw_path(name).exists():
            fetch(name)
    close = load_raw("skfolio")
    runs = evaluate(close)
    performance, facts, curves = summarise(runs)
    facts["break_even_bps"] = break_even_costs(close)
    facts["omitted_drift_cost_bps_a_year"] = drift_costs(close)
    facts["reconciliation"] = reconcile(close, load_raw("arch"))

    source = SOURCES["skfolio"]
    shared = dict(data=f"{source['package']} {source['version']} sp500_index",
                  sample_start=close.index[0].date(), sample_end=DEV_END,
                  execution_lag=EXECUTION_LAG)
    RESULTS.mkdir(exist_ok=True)
    book = RESULTS / "ledger.csv"
    ledger.register(book, role="trial", rule="close above moving average",
                    parameters=f"window={WINDOW}", **shared)
    # Every other series also starts when this warm-up ends, so all depend on it.
    warm_up = f"starts after {WINDOW} closes"
    ledger.register(book, role="benchmark", rule="buy and hold", parameters=warm_up, **shared)
    ledger.register(book, role="benchmark", rule="constant exposure",
                    parameters=f"average of window={WINDOW} rule (hindsight); {warm_up}", **shared)
    for rule, parameters in [
            ("turn of the month", "last trading day of a month and first 3 of the next"),
            ("short-term index reversal", "long if 4-3-2-1 weighted sum of last 4 returns < 0"),
            ("monthly volatility target",
             f"min(1, {VOL_TARGET:.0%} / yearly std of last {VOL_WINDOW} returns) set on first"
             " trading day of month"),
            # Fixed before its run, but after the results of the four rules were known.
            ("equal-weight combination",
             "plain average of the weights of the four rules above at each close")]:
        ledger.register(book, role="trial", rule=rule, parameters=f"{parameters}; {warm_up}",
                        **shared)
        ledger.register(book, role="benchmark", rule="constant exposure",
                        parameters=f"average of {rule} rule (hindsight); {warm_up}", **shared)

    trials = ledger.count_trials(book)  # counted after this run's rows
    facts.update(inference(runs, trials))
    facts["cash"] = cash_study(runs, load_raw("french"), close.index, trials)
    performance.to_csv(RESULTS / "performance.csv", index=False, lineterminator="\n")
    curves.to_csv(RESULTS / "wealth.csv", lineterminator="\n")
    # Lets the tests notice an edited curve without the full data.
    facts["wealth_sha256"] = hashlib.sha256((RESULTS / "wealth.csv").read_bytes()).hexdigest()
    (RESULTS / "facts.json").write_text(json.dumps(facts, indent=2) + "\n")
    (RESULTS / "numbers.tex").write_text(render(RESULTS))
    print(performance.to_string(index=False))
    print(json.dumps(facts, indent=2))


if __name__ == "__main__":
    main()
