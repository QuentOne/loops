"""Turn the committed result files into the LaTeX numbers used by main.tex."""
import json
from datetime import date
from pathlib import Path

import pandas as pd

from lab.data import SOURCES
from lab.ledger import read

BASE_BPS = 5  # the cost level of the headline table
LABELS = {"sma200": "200-day rule", "buy_and_hold": "Buy and hold",
          "constant": "Constant exposure"}


def percent(value, digits=1):
    return f"${100 * value:.{digits}f}\\%$"


def plain(value, digits=2):
    return f"${value:.{digits}f}$"


def day(text):
    when = date.fromisoformat(text)
    return f"{when.day}~{when:%B %Y}"


def table(rows):
    return "%\n" + "".join(" & ".join(row) + r" \\" + "\n" for row in rows)


def render(results):
    """The full text of numbers.tex, from the files in `results` only."""
    results = Path(results)
    runs = pd.read_csv(results / "performance.csv").set_index(["strategy", "cost_bps"])
    facts = json.loads((results / "facts.json").read_text())
    book = read(results / "ledger.csv")
    match = facts["reconciliation"]
    levels = sorted(runs.index.unique("cost_bps"))
    base = runs.xs(BASE_BPS, level="cost_bps")
    rule, constant = base.loc["sma200"], base.loc["constant"]

    headline = [[label, percent(r["return"]), percent(r["volatility"]), plain(r["sharpe"]),
                 percent(r["max_drawdown"]), plain(r["turnover"]), percent(r["exposure"], 0)]
                for name, label in LABELS.items() for r in [base.loc[name]]]

    def by_cost(field, show):
        return table([label] + [show(runs.loc[(name, bps), field]) for bps in levels]
                     for name, label in LABELS.items())

    macros = {
        "SkfolioVersion": SOURCES["skfolio"]["version"],
        "ArchVersion": SOURCES["arch"]["version"],
        "FirstReturnDay": day(facts["first_return_day"]),
        "LastReturnDay": day(facts["last_return_day"]),
        "ReturnDays": f"{facts['return_days']:,}",
        "BaseCost": str(BASE_BPS),
        "HighCost": str(levels[-1]),
        "CostHeader": " & ".join(f"{bps}~bps" for bps in levels),
        "HeadlineRows": table(headline),
        "ReturnByCostRows": by_cost("return", percent),
        "SharpeByCostRows": by_cost("sharpe", plain),
        "RuleReturn": percent(rule["return"]),
        "HoldReturn": percent(base.loc["buy_and_hold", "return"]),
        "RuleSharpe": plain(rule["sharpe"]),
        "ConstantSharpe": plain(constant["sharpe"]),
        "RuleExposure": percent(rule["exposure"], 0),
        "RuleTrades": str(facts["trades"]),
        "SharpeGapT": plain(facts["sharpe_gap_t"], 1),
        "CommonDays": f"{match['common_days']:,}",
        "UnmatchedDays": str(match["days_in_one_source_only"]),
        "MaxGapPoints": plain(match["max_gap_points"], 6),
        "MaxGapDate": day(match["max_gap_date"]),
        "MaxGapBps": plain(match["max_gap_bps"], 4),
        "LedgerTrials": str(sum(row["role"] == "trial" for row in book)),
        "LedgerBenchmarks": str(sum(row["role"] == "benchmark" for row in book)),
    }
    lines = [f"\\newcommand{{\\{name}}}{{{text}}}" for name, text in macros.items()]
    return "% Written by run.py. Do not edit.\n" + "\n".join(lines) + "\n"
