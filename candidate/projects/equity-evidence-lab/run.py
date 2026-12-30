"""Rebuild every committed result: python3 run.py

Downloads the data if needed, runs the three fixed rules and their comparisons, and
rewrites everything in results/, including the numbers used by the slides.
"""
import hashlib
import json
from itertools import combinations
from pathlib import Path

import pandas as pd

from fetch_data import fetch
from lab import ledger
from lab.data import DEV_END, SOURCES, load_raw, raw_path, reconcile
from lab.engine import (EXECUTION_LAG, backtest, break_even_bps, metrics, reversal_weight,
                        sharpe_difference_t, sma_weight, turn_of_month_weight, wealth)
from lab.report import BASE_BPS, CONSTANT_OF, render

RESULTS = Path(__file__).resolve().parent / "results"
WINDOW = 200  # fixed before the first run, not tuned
COSTS_BPS = [0, 5, 10, 20]


def rule_weights(close):
    """The three rules, one fixed variant each, from the end of the longest warm-up."""
    trend = sma_weight(close, WINDOW)
    started = trend.notna()
    return {
        "sma200": trend,
        "turn_of_month": turn_of_month_weight(close.index).where(started),
        "reversal": reversal_weight(close).where(started),
    }


def all_weights(close):
    """The rules, buy and hold, and constant exposure at each rule's own average."""
    rules = rule_weights(close)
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
                              for a, b in combinations(CONSTANT_OF, 2)},
    }
    curves = pd.DataFrame({name: wealth(result["net"]) for name, result in base.items()})
    curves = curves.groupby(curves.index.strftime("%Y-%m")).last().round(4)
    curves.insert(0, "year", [round(int(m[:4]) + int(m[5:]) / 12, 4) for m in curves.index])
    return performance, facts, curves.rename_axis("month")


def main():
    for name in SOURCES:
        if not raw_path(name).exists():
            fetch(name)
    close = load_raw("skfolio")
    performance, facts, curves = summarise(evaluate(close))
    facts["break_even_bps"] = break_even_costs(close)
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
            ("short-term index reversal", "long if 4-3-2-1 weighted sum of last 4 returns < 0")]:
        ledger.register(book, role="trial", rule=rule, parameters=f"{parameters}; {warm_up}",
                        **shared)
        ledger.register(book, role="benchmark", rule="constant exposure",
                        parameters=f"average of {rule} rule (hindsight); {warm_up}", **shared)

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
