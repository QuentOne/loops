"""Turn the committed result files into the LaTeX numbers used by main.tex."""
import json
from datetime import date
from pathlib import Path

import pandas as pd

from lab.data import SOURCES
from lab.inference import BLOCK_DAYS, OTHER_BLOCK_DAYS
from lab.ledger import count_trials, read

BASE_BPS = 5  # the cost level of the headline table
COMBINATION = "combination"  # the plain average of the four rules
# Each trial (the four rules, then their combination) and the constant exposure at its
# own average.
CONSTANT_OF = {"sma200": "constant", "turn_of_month": "constant_turn_of_month",
               "reversal": "constant_reversal", "vol_target": "constant_vol_target",
               COMBINATION: "constant_combination"}
RULES = [name for name in CONSTANT_OF if name != COMBINATION]
LABELS = {"sma200": "200-day rule", "turn_of_month": "Turn of the month",
          "reversal": "Reversal", "vol_target": "Volatility target",
          COMBINATION: "Combination"}
MACRO_NAMES = {"sma200": "Trend", "turn_of_month": "Turn", "reversal": "Reversal",
               "vol_target": "Vol", COMBINATION: "Combo"}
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
    """Table rows: buy and hold, then each trial above its constant exposure."""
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


def render(results):
    """The full text of numbers.tex, from the files in `results` only."""
    results = Path(results)
    runs = pd.read_csv(results / "performance.csv").set_index(["strategy", "cost_bps"])
    facts = json.loads((results / "facts.json").read_text())
    book = read(results / "ledger.csv")
    match = facts["reconciliation"]
    curves = pd.read_csv(results / "wealth.csv", index_col="month")
    levels = sorted(runs.index.unique("cost_bps"))
    base = runs.xs(BASE_BPS, level="cost_bps")

    def headline(name):
        r = base.loc[name]
        return [percent(r["return"]), percent(r["volatility"]), plain(r["sharpe"]),
                percent(r["max_drawdown"]), plain(r["turnover"]), percent(r["exposure"], 0)]

    periods = [[label, *(plain(g[name] / g[constant]) for name, constant in CONSTANT_OF.items())]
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

    def break_even(name, measure):
        if name not in CONSTANT_OF:  # only a trial is compared with a constant
            return ""
        cost = facts["break_even_bps"][name][measure]
        return "none" if cost is None else plain(cost, 1)

    def by_cost(name):
        return [*(percent(runs.loc[(name, bps), "return"]) for bps in levels),
                *(plain(runs.loc[(name, bps), "sharpe"]) for bps in levels),
                break_even(name, "return"), break_even(name, "sharpe")]

    study = facts["combination"]
    correlation = study["active_correlation"]
    correlations = [[LABELS[a], *(plain(correlation[f"{b}, {a}"]) if j < i else
                                  plain(1) if j == i else "" for j, b in enumerate(RULES)),
                     percent(study["active_volatility"][a]),
                     f"{plain(study['gross_active_mean_bps_a_year'][a], 0)}~bps",
                     percent(study["share_of_gross_active_mean"][a], 0)]
                    for i, a in enumerate(RULES)]

    cash = facts["cash"]

    def cash_row(label, version, name, last):
        found, sharpe = cash[version], cash[version]["sharpe"]
        gap = found["sharpe_gap_bootstrap"]["rules"][name]
        ends = gap["intervals"][str(BLOCK_DAYS)]
        return [label, plain(sharpe[name]), plain(sharpe[CONSTANT_OF[name]]),
                plain(gap["observed"]), interval(ends["single"]), interval(ends["bonferroni"]),
                if_known(found["deflated_sharpe"]["rules"][name]["deflated"], 2), last]

    cash_rows = "\\addlinespace\n".join(
        table([cash_row(f"{LABELS[name]}, zero cash", "zero_cash", name, ""),
               cash_row(r"\quad over the cash rate", "cash_rate", name,
                        percent(cash["dividend_yield_restoring_zero_cash_gap"][name]))]
              ).removeprefix("%\n") for name in CONSTANT_OF)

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
        "ByCostRows": by_strategy(by_cost),
        "PeriodRows": table(periods),
        "ActiveRows": table(correlations),
        "CashRows": "%\n" + cash_rows,
        "CashLastDay": day(cash["last_day"]),
        "CashDays": f"{cash['days']:,}",
        "CashRate": percent(cash["average_rate_a_year"]),
        "CommonDays": f"{match['common_days']:,}",
        "UnmatchedDays": str(match["days_in_one_source_only"]),
        "MaxGapPoints": plain(match["max_gap_points"], 6),
        "MaxGapDate": day(match["max_gap_date"]),
        "IntervalLevel": f"{100 * (1 - luck):.0f}\\%",
        "BonferroniLevel": f"{100 * (1 - luck / bootstrap['trials']):.4g}\\%",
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
    drift = facts["omitted_drift_cost_bps_a_year"]
    macros["VolDrift"] = plain(drift["vol_target"], 1)
    macros["VolConstantDrift"] = plain(drift["constant_vol_target"], 1)
    for name, prefix in MACRO_NAMES.items():
        macros[f"{prefix}Sharpe"] = plain(base.loc[name, "sharpe"])
        macros[f"{prefix}ConstantSharpe"] = plain(base.loc[CONSTANT_OF[name], "sharpe"])
    combo, constant = base.loc[COMBINATION], base.loc[CONSTANT_OF[COMBINATION]]
    found = bootstrap["rules"][COMBINATION]
    macros |= {
        "TrendExposure": percent(base.loc["sma200", "exposure"], 0),
        "ComboReturn": percent(combo["return"]),
        "ComboConstantReturn": percent(constant["return"]),
        "ComboDrawdown": percent(combo["max_drawdown"]),
        "ComboConstantDrawdown": percent(constant["max_drawdown"]),
        "ComboGap": plain(found["observed"]),
        "ComboInterval": intervals(COMBINATION, BLOCK_DAYS)[0],
        "ComboDrift": plain(drift[COMBINATION], 1),
        "ComboConstantDrift": plain(drift[CONSTANT_OF[COMBINATION]], 1),
        "AverageActiveVolatility": percent(study["average_rule_active_volatility"]),
        "ComboActiveVolatility": percent(study["active_volatility"][COMBINATION]),
        "ComboGrossActive": plain(study["gross_active_mean_bps_a_year"][COMBINATION], 0),
        "AverageRuleCost": plain(study["average_rule_cost_bps_a_year"], 0),
        "NettedCost": plain(study["cost_bps_a_year"], 0),
        "NettingSaved": plain(study["cost_saved_by_netting_bps_a_year"], 0),
        "TrendVolCorrelation": plain(facts["daily_correlation"]["sma200, vol_target"]),
        "TrendVolActiveCorrelation": plain(correlation["sma200, vol_target"]),
        "ReversalSharpeBreakEven": f"{break_even('reversal', 'sharpe')}~bps",
    }
    lines = [f"\\newcommand{{\\{name}}}{{{text}}}" for name, text in macros.items()]
    return "% Written by run.py. Do not edit.\n" + "\n".join(lines) + "\n"
