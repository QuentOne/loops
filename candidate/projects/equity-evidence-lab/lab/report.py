"""Turn the committed result files into the LaTeX numbers used by main.tex."""
import json
from datetime import date
from pathlib import Path

import pandas as pd

from lab.data import SOURCES
from lab.inference import BLOCK_DAYS, OTHER_BLOCK_DAYS
from lab.ledger import count_trials, read

BASE_BPS = 5  # the cost level of the headline table
# Each rule and the constant exposure at its own average.
CONSTANT_OF = {"sma200": "constant", "turn_of_month": "constant_turn_of_month",
               "reversal": "constant_reversal"}
LABELS = {"sma200": "200-day rule", "turn_of_month": "Turn of the month",
          "reversal": "Reversal"}
MACRO_NAMES = {"sma200": "Trend", "turn_of_month": "Turn", "reversal": "Reversal"}
# Chosen with hindsight: the two falls are the index's deepest month-end falls.
# Each period runs from the end of the one before to the end of the month given.
PERIODS = [("Oct 1990 -- Aug 2000", "2000-08"), ("Sep 2000 -- Sep 2002 (fall)", "2002-09"),
           ("Oct 2002 -- Oct 2007", "2007-10"), ("Nov 2007 -- Feb 2009 (fall)", "2009-02"),
           ("Mar 2009 -- Dec 2018", "2018-12")]


def percent(value, digits=1):
    return f"${100 * value:.{digits}f}\\%$"


def plain(value, digits=2):
    return f"${value:.{digits}f}$"


def interval(ends):
    low, high = ends
    return f"${low:.2f}$ to ${high:.2f}$"


def day(text):
    when = date.fromisoformat(text)
    return f"{when.day}~{when:%B %Y}"


def table(rows):
    return "%\n" + "".join(" & ".join(row) + r" \\" + "\n" for row in rows)


def by_strategy(cells):
    """Table rows: buy and hold, then each rule above its constant exposure."""
    rows = table([["Buy and hold", *cells("buy_and_hold")]])
    for name, constant in CONSTANT_OF.items():
        pair = [[LABELS[name], *cells(name)], [r"\quad its constant", *cells(constant)]]
        rows += "\\addlinespace\n" + table(pair).removeprefix("%\n")
    return rows


def period_growth(curves):
    """Growth factor of each curve over each of PERIODS. Curves start from 1."""
    ends = pd.DataFrame([curves[:month].iloc[-1] for _, month in PERIODS],
                        index=[label for label, _ in PERIODS])
    return ends / ends.shift(fill_value=1.0)


def months_ahead_outside_falls(curves):
    """Months in which the rule beat constant exposure, and months counted."""
    ratio = curves["sma200"] / curves["constant"]
    ahead = ratio > ratio.shift(fill_value=1.0)
    ends = [month for _, month in PERIODS]
    in_fall = sum((ahead.index > ends[i - 1]) & (ahead.index <= ends[i]) for i in (1, 3)) > 0
    return int(ahead[~in_fall].sum()), int((~in_fall).sum())


def render(results):
    """The full text of numbers.tex, from the files in `results` only."""
    results = Path(results)
    runs = pd.read_csv(results / "performance.csv").set_index(["strategy", "cost_bps"])
    facts = json.loads((results / "facts.json").read_text())
    book = read(results / "ledger.csv")
    match = facts["reconciliation"]
    curves = pd.read_csv(results / "wealth.csv", index_col="month")
    ahead, outside = months_ahead_outside_falls(curves)
    levels = sorted(runs.index.unique("cost_bps"))
    base = runs.xs(BASE_BPS, level="cost_bps")

    def headline(name):
        r = base.loc[name]
        return [percent(r["return"]), percent(r["volatility"]), plain(r["sharpe"]),
                percent(r["max_drawdown"]), plain(r["turnover"]), percent(r["exposure"], 0)]

    periods = [[label, percent(g["sma200"] - 1), percent(g["constant"] - 1),
                plain(g["sma200"] / g["constant"])]
               for label, g in period_growth(curves).iterrows()]

    def against_constant(g, name):
        rule, constant = g[name], g[CONSTANT_OF[name]]
        return [percent(rule - 1, 0), percent(constant - 1, 0), plain(rule / constant)]

    all_periods = [[label, *(cell for name in CONSTANT_OF for cell in against_constant(g, name))]
                   for label, g in period_growth(curves).iterrows()]

    bootstrap, deflated = facts["sharpe_gap_bootstrap"], facts["deflated_sharpe"]
    luck = bootstrap["alpha"]

    def intervals(name, block):
        found = bootstrap["rules"][name]["intervals"][str(block)]
        return [interval(found["single"]), interval(found["bonferroni"])]

    def if_known(value, digits):  # None: a ledger trial was not run this time
        return "not computed" if value is None else plain(value, digits)

    gap_rows = [[LABELS[name], plain(bootstrap["rules"][name]["observed"]),
                 *intervals(name, BLOCK_DAYS)] for name in CONSTANT_OF]
    other_gap_rows = [[LABELS[name], *(cell for block in OTHER_BLOCK_DAYS
                                       for cell in intervals(name, block))]
                      for name in CONSTANT_OF]
    deflated_rows = [[LABELS[name], plain(row["daily_active_sharpe"], 4), plain(row["skew"], 1),
                      plain(row["kurtosis"], 1), if_known(row["deflated"], 2)]
                     for name, row in deflated["rules"].items()]

    def by_cost(field, show):
        return by_strategy(
            lambda name: [show(runs.loc[(name, bps), field]) for bps in levels])

    names, correlation = list(CONSTANT_OF), facts["daily_correlation"]
    correlations = [[LABELS[a], *(plain(correlation[f"{b}, {a}"]) if j < i else
                                  plain(1) if j == i else "" for j, b in enumerate(names))]
                    for i, a in enumerate(names)]

    def break_even(name, measure):
        cost = facts["break_even_bps"][name][measure]
        return "none" if cost is None else f"{plain(cost, 1)}~bps"

    comparison = [[LABELS[name], f"{facts['trades'][name]:,}",
                   plain(facts["sharpe_gap_t"][name], 1), break_even(name, "return"),
                   break_even(name, "sharpe")] for name in names]

    macros = {
        "SkfolioVersion": SOURCES["skfolio"]["version"],
        "ArchVersion": SOURCES["arch"]["version"],
        "FirstReturnDay": day(facts["first_return_day"]),
        "LastReturnDay": day(facts["last_return_day"]),
        "ReturnDays": f"{facts['return_days']:,}",
        "BaseCost": str(BASE_BPS),
        "MidCost": str(levels[-2]),
        "HighCost": str(levels[-1]),
        "CostHeader": " & ".join(f"{bps}~bps" for bps in levels),
        "HeadlineRows": by_strategy(headline),
        "ReturnByCostRows": by_cost("return", percent),
        "SharpeByCostRows": by_cost("sharpe", plain),
        "PeriodRows": table(periods),
        "AllPeriodRows": table(all_periods),
        "MonthsAhead": str(ahead),
        "MonthsOutsideFalls": str(outside),
        "CorrelationRows": table(correlations),
        "ComparisonRows": table(comparison),
        "CommonDays": f"{match['common_days']:,}",
        "UnmatchedDays": str(match["days_in_one_source_only"]),
        "MaxGapPoints": plain(match["max_gap_points"], 6),
        "MaxGapDate": day(match["max_gap_date"]),
        "MaxGapBps": plain(match["max_gap_bps"], 4),
        "IntervalLevel": f"{100 * (1 - luck):.0f}\\%",
        "BonferroniLevel": f"{100 * (1 - luck / bootstrap['trials']):.1f}\\%",
        "LuckLevel": f"{100 * luck:.0f}\\%",
        "Draws": f"{bootstrap['draws']:,}",
        "BlockDays": str(BLOCK_DAYS),
        "ShortBlockDays": str(OTHER_BLOCK_DAYS[0]),
        "LongBlockDays": str(OTHER_BLOCK_DAYS[1]),
        "GapRows": table(gap_rows),
        "OtherGapRows": table(other_gap_rows),
        "DeflatedRows": table(deflated_rows),
        "DeflatedMark": f"{1 - luck:.2f}",
        "LuckHurdle": if_known(deflated["daily_hurdle"], 4),
        "TrialDeviation": plain(deflated["daily_sharpe_deviation"], 4),
        "LedgerTrials": str(count_trials(results / "ledger.csv")),
        "LedgerBenchmarks": str(sum(row["role"] == "benchmark" for row in book)),
    }
    for name, prefix in MACRO_NAMES.items():
        macros[f"{prefix}Sharpe"] = plain(base.loc[name, "sharpe"])
        macros[f"{prefix}ConstantSharpe"] = plain(base.loc[CONSTANT_OF[name], "sharpe"])
    lines = [f"\\newcommand{{\\{name}}}{{{text}}}" for name, text in macros.items()]
    return "% Written by run.py. Do not edit.\n" + "\n".join(lines) + "\n"
