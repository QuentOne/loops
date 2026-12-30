"""Rebuild every committed result: python3 run.py

Downloads the data if needed, runs the fixed rule and its two comparisons, and
rewrites everything in results/, including the numbers used by the slides.
"""
import json
from pathlib import Path

import pandas as pd

from fetch_data import fetch
from lab import ledger
from lab.data import DEV_END, SOURCES, load_raw, raw_path, reconcile
from lab.engine import (EXECUTION_LAG, backtest, metrics, sharpe_difference_t,
                        sma_weight, wealth)
from lab.report import BASE_BPS, render

RESULTS = Path(__file__).resolve().parent / "results"
WINDOW = 200  # fixed before the first run, not tuned
COSTS_BPS = [0, 5, 10, 20]


def evaluate(close):
    """Backtest the rule and both comparisons over the same days."""
    rule = sma_weight(close, WINDOW)
    started = rule.notna()
    # Hindsight: this average is known only at the end of the sample.
    average = backtest(close, rule, 0)["held"].mean()
    weights = {
        "sma200": rule,
        "buy_and_hold": started.astype(float).where(started),
        "constant": (started * average).where(started),
    }
    return {(name, bps): backtest(close, weight, bps)
            for name, weight in weights.items() for bps in COSTS_BPS}


def summarise(runs):
    """Performance table, sample facts and month-end wealth, all rounded."""
    performance = pd.DataFrame(
        [{"strategy": name, "cost_bps": bps, **metrics(result)}
         for (name, bps), result in runs.items()]).round(6)
    base = {name: result for (name, bps), result in runs.items() if bps == BASE_BPS}
    rule = base["sma200"]
    facts = {
        "first_return_day": str(rule.index[0].date()),
        "last_return_day": str(rule.index[-1].date()),
        "return_days": len(rule),
        "trades": int((rule["turnover"] > 0).sum()),
        "sharpe_gap_t": round(
            float(sharpe_difference_t(rule["net"], base["constant"]["net"])), 4),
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
    facts["reconciliation"] = reconcile(close, load_raw("arch"))

    source = SOURCES["skfolio"]
    shared = dict(data=f"{source['package']} {source['version']} sp500_index",
                  sample_start=close.index[0].date(), sample_end=DEV_END,
                  execution_lag=EXECUTION_LAG)
    RESULTS.mkdir(exist_ok=True)
    book = RESULTS / "ledger.csv"
    ledger.register(book, role="trial", rule="close above moving average",
                    parameters=f"window={WINDOW}", **shared)
    # Both benchmarks also start when the rule's warm-up ends, so they depend on it.
    warm_up = f"starts after {WINDOW} closes"
    ledger.register(book, role="benchmark", rule="buy and hold", parameters=warm_up, **shared)
    ledger.register(book, role="benchmark", rule="constant exposure",
                    parameters=f"average of window={WINDOW} rule (hindsight); {warm_up}", **shared)

    performance.to_csv(RESULTS / "performance.csv", index=False, lineterminator="\n")
    curves.to_csv(RESULTS / "wealth.csv", lineterminator="\n")
    (RESULTS / "facts.json").write_text(json.dumps(facts, indent=2) + "\n")
    (RESULTS / "numbers.tex").write_text(render(RESULTS))
    print(performance.to_string(index=False))
    print(json.dumps(facts, indent=2))


if __name__ == "__main__":
    main()
