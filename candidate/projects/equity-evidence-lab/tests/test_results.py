import hashlib
import json
import re
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import run
from lab import ledger
from lab.data import SOURCES, load_cash_rate, load_close, load_raw, raw_path, reconcile
from lab.engine import add_dividends, daily_cash_rate, metrics, over_cash
from lab.report import (BASE_BPS, COMBINATION, CONSTANT_OF, LABELS, PERIODS, RULES, period_growth,
                        render)

PROJECT = Path(__file__).parents[1]
RESULTS = PROJECT / "results"
EXCERPT = PROJECT / "tests" / "data" / "sp500_1990_1991.csv"
CASH_EXCERPT = PROJECT / "tests" / "data" / "rf_1990_1991.csv"
SLIDES = (PROJECT / "main.tex").read_text()


def offline(prices):
    """Stands in for load_raw: these prices for both price files, and the cash excerpt."""
    return lambda name: load_cash_rate(CASH_EXCERPT) if name == "french" else prices


@pytest.fixture
def table():
    return pd.read_csv(RESULTS / "performance.csv").set_index(["strategy", "cost_bps"])


CONFIG = dict(role="trial", rule="r", parameters="window=200", data="d",
              sample_start="1990-01-02", sample_end="2018-12-31", execution_lag=1)


def test_ledger_adds_each_configuration_once(tmp_path):
    book = tmp_path / "ledger.csv"
    assert ledger.register(book, **CONFIG)
    once = book.read_bytes()
    assert not ledger.register(book, **CONFIG)
    assert book.read_bytes() == once
    assert ledger.register(book, **{**CONFIG, "parameters": "window=100"})
    assert [row["parameters"] for row in ledger.read(book)] == ["window=200", "window=100"]


def test_repeated_full_run_leaves_the_same_files(tmp_path, monkeypatch):
    # The real pipeline, offline: the excerpt stands in for both downloads.
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(run, "raw_path", lambda name: EXCERPT)
    monkeypatch.setattr(run, "load_raw", offline(load_close(EXCERPT)))
    run.main()
    first = {path.name: path.read_bytes() for path in run.RESULTS.iterdir()}
    run.main()
    assert {path.name: path.read_bytes() for path in run.RESULTS.iterdir()} == first
    assert len(ledger.read(run.RESULTS / "ledger.csv")) == 11


def test_a_window_change_is_recorded_for_every_series(tmp_path, monkeypatch):
    # The window sets the start day of every series, so each needs a new row.
    # Made-up prices. An earlier version ran the 100-day window on the 1990-1991
    # excerpt, and checked only the ledger rows; the slides disclose it.
    steps = np.random.default_rng(0).normal(0, 0.01, 500) + 0.01 * np.sin(np.arange(500) / 8)
    made_up = pd.Series(100 * np.cumprod(1 + steps), pd.bdate_range("1990-01-02", periods=500))
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(run, "raw_path", lambda name: EXCERPT)
    monkeypatch.setattr(run, "load_raw", offline(made_up))
    run.main()
    monkeypatch.setattr(run, "WINDOW", 100)
    run.main()
    rules = [row["rule"] for row in ledger.read(run.RESULTS / "ledger.csv")]
    assert len(rules) == 22 and rules[:11] == rules[11:]
    # The old window's trial still counts, and its missing Sharpe ratio is not ignored.
    facts = json.loads((run.RESULTS / "facts.json").read_text())
    assert facts["sharpe_gap_bootstrap"]["trials"] == 10
    assert facts["deflated_sharpe"]["daily_hurdle"] is None
    assert facts["cash"]["cash_rate"]["sharpe_gap_bootstrap"]["trials"] == 10


def test_committed_ledger_has_one_current_row_per_configuration():
    book = ledger.read(RESULTS / "ledger.csv")
    rows = [tuple(row.values()) for row in book]
    assert len(rows) == len(set(rows))
    # One trial per rule, one for their combination and one constant exposure for each: no other variant.
    assert [(row["role"], row["rule"]) for row in book] == [
        ("trial", "close above moving average"), ("benchmark", "buy and hold"),
        ("benchmark", "constant exposure"),
        ("trial", "turn of the month"), ("benchmark", "constant exposure"),
        ("trial", "short-term index reversal"), ("benchmark", "constant exposure"),
        ("trial", "monthly volatility target"), ("benchmark", "constant exposure"),
        ("trial", "equal-weight combination"), ("benchmark", "constant exposure")]
    assert ledger.count_trials(RESULTS / "ledger.csv") == 5
    assert all(str(run.WINDOW) in row["parameters"] for row in book)


def test_all_series_share_the_same_days():
    runs = run.evaluate(load_close(EXCERPT))
    first = runs["sma200", 0].index
    assert len(runs) == 44  # four rules, the combination, their constants and buy and hold, at four costs
    assert all(result.index.equals(first) for result in runs.values())
    for name, constant in CONSTANT_OF.items():
        assert runs[constant, 0]["held"].iloc[0] == pytest.approx(runs[name, 0]["held"].mean())
        assert runs[constant, 0]["held"].nunique() == 1
    # 200 closes for the mean, one more to trade, one more to earn.
    assert first[0] == load_close(EXCERPT).index[201]


def test_slide_numbers_match_the_committed_results():
    assert (RESULTS / "numbers.tex").read_text() == render(RESULTS)


def test_a_changed_result_changes_the_slide_numbers(tmp_path):
    shutil.copytree(RESULTS, tmp_path / "results")
    path = tmp_path / "results" / "performance.csv"
    table = pd.read_csv(path)
    table.loc[(table.strategy == "sma200") & (table.cost_bps == 5), "sharpe"] += 0.01
    table.to_csv(path, index=False)
    assert render(tmp_path / "results") != (RESULTS / "numbers.tex").read_text()


# Numbers that define something. Everything else, costs included, must be a macro.
DEFINITIONS = [r"S\&P 500", "200-day", "200 closes", "$t+1$", "$t+2$", r"\sqrt{252}", "252 days",
               "4r_t+3r_{t-1}+2r_{t-2}+r_{t-3}<0",
               "1(4)", "15(5)", "40(5)", "47(5)", "64(2)", "132(1)",
               "45(1)", "72(4)", r"Economics} 138", r"$\min(1,\,10\%/\sigma)$",
               "last 21 daily returns", r"A 10\% target", "Of 103 strategies, 53 had",
               "8 of them significantly", "a 100-day trend window",
               # the two formulas of the Deflated Sharpe Ratio
               r"\mathrm{SR}_0=\sqrt{V}\,[(1-\gamma)\,\Phi^{-1}(1-1/N)"
               r"+\gamma\,\Phi^{-1}(1-1/(Ne))],\quad \gamma\approx0.5772",
               r"(\mathrm{SR}-\mathrm{SR}_0)\sqrt{T-1}\,"
               r"/\sqrt{1-s\,\mathrm{SR}+(k-1)\,\mathrm{SR}^2/4}", r"$\mathrm{SR}_0$"]


def typed_numbers(slides):
    """Numbers typed into the text, apart from definitions, dates and years."""
    text = " ".join(slides[slides.index(r"\title{"):].split())
    text = re.sub(r"\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}", "", text, flags=re.S)
    text = re.sub(r"\d*\.?\d+(em|pt|\\\w+)|\\(multicolumn|arraystretch\})\{[\d.]+\}"
                  r"|\\cmidrule\(l?r?\)\{\d+-\d+\}", "",
                  text)  # lengths, layout
    for phrase in DEFINITIONS:
        text = re.sub(r"(?<![\d.])" + re.escape(phrase), "", text)
    months = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
    text = re.sub(rf"\b(?:\d\d?--)?\d\d? (?:{months})[a-z]* (?=\d{{4}}\b)", "", text)
    text = re.sub(r"\b(19[89]\d|1897|1926|20[012]\d)(?!\d|\.\d|,\d|\s*\\%)", "", text)
    return re.findall(r"\d[\d.,]*", text)


def test_slides_contain_no_typed_result():
    assert typed_numbers(SLIDES) == []


@pytest.mark.parametrize("typed", [
    "traded 190 times", "traded 1,838 times", "exposure of 75\\%", "a return of $7$", "0.63",
    "breaks even at 7~bps", "breaks even at 10~bps", "a gap of $0.12$", "a 95\\% interval", "breaks even at 24.10~bps", "3 trials", "4 trials", "ahead in 175 of the months"])
def test_a_result_typed_into_the_slides_is_noticed(typed):
    assert typed_numbers(SLIDES.replace(r"\end{document}", typed + "\n\\end{document}"))


def test_a_changed_month_in_the_curves_is_noticed(tmp_path):
    def intact(results):
        found = hashlib.sha256((results / "wealth.csv").read_bytes()).hexdigest()
        return found == json.loads((results / "facts.json").read_text())["wealth_sha256"]

    assert intact(RESULTS), "wealth.csv is not the file run.py wrote; run it again"
    shutil.copytree(RESULTS, tmp_path / "results")
    path = tmp_path / "results" / "wealth.csv"
    lines = path.read_text().splitlines()
    lines[100] = lines[100][:-1] + str((int(lines[100][-1]) + 1) % 10)  # one last digit
    path.write_text("\n".join(lines) + "\n")
    assert not intact(tmp_path / "results")


def frame(title):
    """The slide with this title, with its line breaks and spacing evened out."""
    text = " ".join(SLIDES.split())
    start = text.index(r"\begin{frame}{" + title + "}")
    return text[start:text.index(r"\end{frame}", start)]


def test_slide_wording_agrees_with_the_results(table):
    facts = json.loads((RESULTS / "facts.json").read_text())
    assert (table.groupby("strategy").size() == 4).all() and len(table) == 44
    hold = table.loc["buy_and_hold"]
    trend, turn, reversal, vol, combo = ((table.loc[a], table.loc[b]) for a, b in CONSTANT_OF.items())

    def lead(pair, field):  # the costs, in bps, at which the rule is above its constant
        return [bps for bps in run.COSTS_BPS if pair[0][field][bps] > pair[1][field][bps]]

    assert r"200-day trend: \TrendSharpe{} against \TrendConstantSharpe{} (ahead)" in SLIDES
    assert r"Turn of the month: \TurnSharpe{} against \TurnConstantSharpe{} (behind)" in SLIDES
    assert r"Reversal: \ReversalSharpe{} against \ReversalConstantSharpe{} (behind)" in SLIDES
    assert r"Volatility target: \VolSharpe{} against \VolConstantSharpe{} (ahead)" in SLIDES
    assert r"\ComboSharpe{} against \ComboConstantSharpe{} (ahead)" in SLIDES
    sharpe = r"At \BaseCost~bps two rules and the combination beat their constants on Sharpe"
    assert lead(combo, "sharpe") == [0, 5, 10]
    assert BASE_BPS == 5
    assert lead(trend, "sharpe") == [0, 5, 10, 20]
    assert lead(reversal, "sharpe") == [0]
    assert lead(turn, "sharpe") == []
    assert lead(vol, "sharpe") == [0, 5, 10, 20]
    costs = frame(r"At \HighCost~bps only the volatility target still beat its constant exposure"
                  " on return")
    # Its table shows both measures at every cost, and both break-even costs.
    assert r"Cost & \CostHeader & \CostHeader & return & Sharpe" in costs and r"\ByCostRows" in costs
    numbers = (RESULTS / "numbers.tex").read_text()
    for name in CONSTANT_OF:
        even = facts["break_even_bps"][name]
        cells = [LABELS[name], *(f"${100 * table.loc[(name, bps), 'return']:.1f}\\%$" for bps in run.COSTS_BPS),
                 *(f"${table.loc[(name, bps), 'sharpe']:.2f}$" for bps in run.COSTS_BPS),
                 *("none" if cost is None else f"${cost:.1f}$" for cost in even.values())]
        assert " & ".join(cells) + r" \\" in numbers
    assert lead(combo, "return") == [0, 5]
    assert all(pair[0]["return"][20] > 0 for pair in (trend, vol, combo))
    assert lead(vol, "return") == [0, 5, 10, 20]
    assert lead(trend, "return") == [0, 5, 10]
    assert lead(reversal, "return") == [0, 5]
    assert lead(turn, "return") == [0]
    assert turn[0]["return"][20] < 0 and reversal[0]["return"][20] < 0

    text = frame(sharpe)
    assert ("\\textbf{Turn of the month} returned slightly less than its constant and the"
            " \\textbf{reversal} more, both at higher volatility and with deeper worst"
            " drawdowns") in text
    assert 0 < (turn[1]["return"] - turn[0]["return"])[5] < 0.002
    assert (turn[0]["volatility"] / turn[1]["volatility"])[5] > 2
    assert reversal[0]["return"][5] > reversal[1]["return"][5]
    assert reversal[0]["volatility"][5] > reversal[1]["volatility"][5]
    for rule, constant in (turn, reversal):
        assert rule["max_drawdown"][5] < constant["max_drawdown"][5]
    assert ("\\textbf{200-day rule, volatility target and combination} returned more than their constants, at"
            " lower volatility and with shallower worst drawdowns, but less than buy and"
            " hold") in text
    for rule, constant in (trend, vol, combo):
        assert constant["return"][5] < rule["return"][5] < hold["return"][5]
        assert rule["volatility"][5] < constant["volatility"][5]
        assert rule["max_drawdown"][5] > constant["max_drawdown"][5]

    text = costs
    assert "``None'': behind even at zero cost" in text
    assert r"\textbf{The \BaseCost~bps is our assumption}, not a sourced figure" in text
    assert (r"The reversal leads its constant on Sharpe below about \ReversalSharpeBreakEven{} and"
            r" trails above. No other Sharpe verdict changes between zero and \MidCost~bps") in text
    even = {name: costs["sharpe"] for name, costs in facts["break_even_bps"].items()}
    assert [name for name, cost in even.items() if cost and cost < 10] == ["reversal"]
    # Break-even costs are found by varying the cost, so "all net of 5 bps" would be wrong.
    assert "net of" not in text.lower()
    assert all(0 < facts["break_even_bps"][name]["return"] < 10
               for name in ("turn_of_month", "reversal", COMBINATION))
    assert all(facts["break_even_bps"][name]["return"] > 10 for name in ("sma200", "vol_target"))
    assert r"\newcommand{\MidCost}{10}" in numbers and r"\newcommand{\HighCost}{20}" in numbers


def test_interval_and_deflated_sharpe_wording_agrees_with_the_results(table):
    facts = json.loads((RESULTS / "facts.json").read_text())
    bootstrap, deflated = facts["sharpe_gap_bootstrap"], facts["deflated_sharpe"]
    trials = ledger.count_trials(RESULTS / "ledger.csv")
    assert bootstrap["trials"] == deflated["trials"] == trials == 5
    base = table.xs(BASE_BPS, level="cost_bps")

    frame("No edge is shown: every interval for the Sharpe gap includes zero")
    shown = frame("For all four rules and the combination, the Sharpe gap could be zero")
    assert "Every interval includes zero}, at each block length, with or without" in shown
    assert "each is more than twice as wide as the gap itself is large" in shown
    assert list(bootstrap["rules"]) == list(CONSTANT_OF)
    for name, constant in CONSTANT_OF.items():
        rule = bootstrap["rules"][name]
        gap = base["sharpe"][name] - base["sharpe"][constant]
        assert rule["observed"] == pytest.approx(gap, abs=1e-4)
        assert list(rule["intervals"]) == ["21", "5", "63"]
        for found in rule["intervals"].values():
            for low, high in found.values():
                assert low < 0 < high and low < gap < high
                assert high - low > 2 * abs(gap)

    # "Come closest": these two have the highest lower ends, at every block length.
    closest = {"vol_target", COMBINATION}
    assert r"\textbf{The volatility target and the combination come closest}" in shown
    assert r"but even their \IntervalLevel{} intervals reach below zero" in shown
    for block in ("21", "5", "63"):
        for kind in ("single", "bonferroni"):
            ends = {name: rule["intervals"][block][kind] for name, rule in bootstrap["rules"].items()}
            assert set(sorted(ends, key=lambda name: ends[name][0])[-2:]) == closest
            # Also closer to zero than any end of the others, on either side.
            assert set(sorted(ends, key=lambda name: min(-ends[name][0], ends[name][1]))[:2]
                       ) == closest

    text = frame(r"No rule, nor the combination, reaches \DeflatedMark{} on the Deflated Sharpe Ratio")
    rules, hurdle = deflated["rules"], deflated["daily_hurdle"]
    assert all(rule["deflated"] < 0.95 for rule in rules.values())
    assert r"\textbf{200-day rule, turn of the month and volatility target:} below the hurdle" in text
    assert r"\textbf{Reversal and combination:} above the hurdle" in text
    assert [name for name in rules if rules[name]["daily_active_sharpe"] > hurdle] == [
        "reversal", COMBINATION]
    assert "Its average daily return was higher than its constant's, but so was its volatil" in text
    assert rules["reversal"]["daily_active_sharpe"] > 0
    assert base["volatility"]["reversal"] > base["volatility"]["constant_reversal"]
    assert "ranks last here but has the largest Sharpe gap of the four rules" in text
    assert "Its gap comes almost entirely from lower volatility" in text
    scores = {name: rule["deflated"] for name, rule in rules.items()}
    gaps = {name: bootstrap["rules"][name]["observed"] for name in RULES}
    assert min(scores, key=scores.get) == max(gaps, key=gaps.get) == "vol_target"
    assert max(scores, key=scores.get) == "reversal"
    # At its constant's volatility, the rule's mean return would leave under 5% of the gap.
    mean = base["sharpe"] * base["volatility"]
    rule, constant = mean["vol_target"], mean["constant_vol_target"]
    assert 0 < rule / constant - 1 < 0.02  # "barely higher"
    assert ((rule - constant) / base["volatility"]["constant_vol_target"]) / gaps["vol_target"] < 0.05


def test_slides_and_readme_define_the_volatility_rule_and_its_limits():
    text = frame("The volatility rule is a simplified variant of a published idea")
    assert (run.VOL_TARGET, run.VOL_WINDOW) == (0.10, 21)
    for needed in [
            "At the close of each month's first trading day", r"\min(1,\,10\%/\sigma)",
            "last 21 daily returns", "Hold it until the next monthly decision takes effect",
            "Moreira, Muir", "Harvey, Hoyle, Korgaonkar, Rattray, Sargaison, Van Hemert",
            "Cederburg, O'Doherty, Wang, Yan", "53 had a higher Sharpe ratio",
            "simplified long-only variant}, not a replication",
            "were fixed before its first run, and no other choice was backtested on market data",
            "only search extracts"]:
        assert needed in text
    readme = " ".join((PROJECT / "README.md").read_text().split())
    for needed in ["min(1, 10% / volatility), decided at the close of each month's first trading day",
                   "10.1111/jofi.12513", "10.3905/jpm.2018.45.1.014",
                   "10.1016/j.jfineco.2020.04.015", "simplified long-only variant",
                   "fixed before its first run"]:
        assert needed in readme
    assert SLIDES.count(r"\begin{frame}") <= 18


def test_omitted_drift_cost_is_shown():
    text = frame(r"At \HighCost~bps only the volatility target still beat its constant exposure"
                 " on return")
    for needed in [r"\textbf{Omitted from every result.}", r"\VolDrift~bps a year for the volatility",
                   r"\VolConstantDrift{} and \ComboConstantDrift{} for their constants", r"\ComboDrift{} for the combination, against"]:
        assert needed in text
    drift = json.loads((RESULTS / "facts.json").read_text())["omitted_drift_cost_bps_a_year"]
    assert list(drift) == ["vol_target", COMBINATION, *CONSTANT_OF.values()]


def test_slides_disclose_the_earlier_test_window_and_circular_blocks():
    book = frame(r"\LedgerTrials{} trials are recorded, and choosing these rules was not blind")
    assert ("An earlier version of one test also ran a 100-day trend window, on the 1990--1991"
            " excerpt. It checked only the ledger rows, not the performance."
            " No other window, weighting or combination was backtested on market data.") in book
    assert r"\textbf{circular}: the end of the data runs on into its start" in SLIDES
    assert "resamples of circular blocks" in SLIDES
    assert "last slide" not in SLIDES


def test_slides_explain_the_interval_and_the_deflated_sharpe_ratio():
    text = " ".join(SLIDES.split())
    for needed in [
            "always take the \\textbf{same days}", "\\textbf{not proof of no effect}",
            "plain percentile bootstrap, not the studentized method of Ledoit and Wolf",
            "constant's exposure stays at its hindsight value in every draw",
            "a rule with no timing skill gains nothing over its constant on average, so zero"
            " is the right baseline. On raw returns, the index's own rise would look like skill",
            r"A variance from \LedgerTrials{} trials is a poor estimate",
            "It is not the probability that a rule works", "allow for the \\LedgerTrials{} trials",
            "Nor do the wide intervals show that none has"]:
        assert needed in text
    assert "not yet corrected" not in text.lower() and "new rule" not in text


def test_break_even_costs_fit_the_cost_table(table):
    facts = json.loads((RESULTS / "facts.json").read_text())
    for name, constant in CONSTANT_OF.items():
        for measure, cost in facts["break_even_bps"][name].items():
            ahead = table.loc[name, measure] > table.loc[constant, measure]
            assert ahead.tolist() == [cost is not None and bps < cost for bps in ahead.index]


def test_slides_disclose_sources_trials_and_hindsight():
    text = " ".join(SLIDES.split())
    for needed in [
            "Lakonishok, Smidt", "McConnell, Xu", "Baltussen, van Bekkum, Da",
            "\\textbf{Our adaptation}, long or flat, not the paper's long/short rule",
            "McConnell and Xu (data to 2005), Baltussen, van Bekkum and Da (published in 2019)",
            "Brock, Lakonishok, LeBaron", "Moving-average rules on the Dow Jones index, 1897--1986",
            "did not confirm that the paper tests this exact 200-day rule",
            r"\textbf{unscheduled closings}, such as 29--30 October 2012, which nobody knew",
            "They may match its own measure, but we did not confirm that in its text",
            "Calendar assumed known", "We saw only abstracts and search summaries",
            "Moreira and Muir (2017) and Harvey and others (data to 2017) used years inside our"
            " sample",
            "We did not confirm the sample years of Cederburg and others",
            r"\LedgerTrials{} trials, one per rule and one for the combination",
            r"index points, first reached on \MaxGapDate."]:
        assert needed in text
    assert r"\newcommand{\MaxGapDate}{5~December 2014}" in (RESULTS / "numbers.tex").read_text()


def test_period_slide_says_only_what_the_monthly_series_shows():
    curves = pd.read_csv(RESULTS / "wealth.csv", index_col="month")
    # The periods cover every month, in order and without a gap.
    ends = [month for _, month in PERIODS]
    assert ends == sorted(ends) and ends[-1] == curves.index[-1]
    labels = [label.replace(" (fall)", "").split(" -- ") for label, _ in PERIODS]
    months = [[f"{pd.Timestamp('1 ' + text):%Y-%m}" for text in label] for label in labels]
    assert months[0][0] == curves.index[0]
    for i, (first, last) in enumerate(months):
        assert last == ends[i]
        if i:
            assert curves.index.get_loc(first) == curves.index.get_loc(ends[i - 1]) + 1

    # "The index's two deepest between month-ends": worst fall after each peak.
    hold = curves["buy_and_hold"]
    peak = hold.where(hold == hold.cummax()).ffill()
    fall = hold / peak - 1
    peak_month = pd.Series(hold.index, hold.index).where(hold == hold.cummax()).ffill()
    deepest = fall.groupby(peak_month).agg(["min", "idxmin"]).sort_values("min").head(2)
    marked = [(ends[i - 1], ends[i]) for i, (label, _) in enumerate(PERIODS) if "fall" in label]
    assert sorted(zip(deepest.index, deepest["idxmin"])) == marked

    # The title, net over each whole period and relative to constant exposure.
    growth = period_growth(curves)
    assert growth.prod().tolist() == pytest.approx(curves.iloc[-1][growth.columns].tolist())
    ahead = growth["sma200"] > growth["constant"]
    assert ahead.tolist() == [False, True, False, True, False]
    assert ahead.tolist() == ["fall" in label for label in growth.index]
    assert (growth["sma200"][ahead] < 1).all()  # "still lost money in each fall"
    assert (growth["vol_target"][ahead] < 1).all()


def test_the_slide_with_all_periods_says_only_what_the_series_show():
    text = frame("March 2009 to 2018: every rule and the combination trailed its constant")
    growth = period_growth(pd.read_csv(RESULTS / "wealth.csv", index_col="month"))
    ratio = {name: growth[name] / growth[constant] for name, constant in CONSTANT_OF.items()}
    ahead = {name: (values > 1).tolist() for name, values in ratio.items()}
    assert PERIODS[-1] == ("Mar 2009 -- Dec 2018", "2018-12")
    assert not any(periods[-1] for periods in ahead.values())
    assert (r"\textbf{200-day rule and volatility target:} ahead of their constants in the two"
            r" falls only, and both still \textbf{lost money} in each fall") in text
    assert ahead["vol_target"] == [False, True, False, True, False]
    assert ahead["sma200"] == [False, True, False, True, False]
    assert (r"\textbf{Turn of the month:} ahead in the first and third periods, behind in the"
            " others") in text
    assert ahead["turn_of_month"] == [True, False, True, False, False]
    assert ("ahead in the first two periods, about level in the third and behind in the last"
            " two") in text
    assert (ratio["reversal"].iloc[:2] > 1.1).all() and (ratio["reversal"].iloc[3:] < 0.98).all()
    assert ratio["reversal"].iloc[2] == pytest.approx(1, abs=0.005)
    assert "The periods are ours, so this is no test of the 2019 paper's finding" in text
    assert (r"\textbf{Combination:} ahead in the first period and in both falls, about level in the"
            " third and behind in the last") in text
    assert (ratio[COMBINATION].iloc[[0, 1, 3]] > 1.05).all()
    assert ratio[COMBINATION].iloc[2] == pytest.approx(1, abs=0.005)
    # The chart draws buy and hold, every rule and the combination, and says what it omits.
    drawn = re.findall(r"y=(\w+)\]\{results/wealth.csv", text)
    assert set(drawn) == {"buy_and_hold", *CONSTANT_OF} and "Constants are not drawn" in text
    assert r"chosen with \textbf{hindsight}" in text
    assert "the falls are the index's two deepest between month-ends" in text


def test_committed_results_stay_inside_the_development_sample(table):
    facts = json.loads((RESULTS / "facts.json").read_text())
    curves = pd.read_csv(RESULTS / "wealth.csv", index_col="month")
    assert facts["last_return_day"] == facts["reconciliation"]["end"] == "2018-12-31"
    assert curves.index.max() == "2018-12"
    # The plotted curves end where the annual returns say they should.
    for name in curves.columns.drop("year"):
        total = (1 + table.loc[(name, 5), "return"]) ** (facts["return_days"] / 252)
        assert curves[name].iloc[-1] == pytest.approx(total, rel=1e-3)


@pytest.mark.skipif(not all(raw_path(name).exists() for name in SOURCES),
                    reason="full data not downloaded; python3 run.py fetches it")
def test_committed_results_can_be_recomputed(table):
    close = load_raw("skfolio")
    # First, so that a broken seal stops here instead of showing later results.
    assert close.index[-1] == pd.Timestamp("2018-12-31")
    runs = run.evaluate(close)
    performance, facts, curves = run.summarise(runs)
    facts.update(run.inference(runs, ledger.count_trials(RESULTS / "ledger.csv")))
    facts["break_even_bps"] = run.break_even_costs(close)
    facts["omitted_drift_cost_bps_a_year"] = run.drift_costs(close)
    facts["reconciliation"] = reconcile(close, load_raw("arch"))
    monthly = load_raw("french")
    assert monthly.index[-1] == pd.Period("2018-11")
    facts["cash"] = run.cash_study(runs, monthly, close.index, 5)
    # The committed (rounded) yields bring each gap back to its committed zero-cash value.
    cash, saved_cash = daily_cash_rate(monthly, close.index), facts["cash"]
    for name, constant in CONSTANT_OF.items():
        a, b = (metrics(add_dividends(over_cash(runs[s, BASE_BPS], cash),
                saved_cash["dividend_yield_restoring_zero_cash_gap"][name]))["sharpe"]
                for s in (name, constant))
        assert a - b == pytest.approx(
            saved_cash["zero_cash"]["sharpe_gap_bootstrap"]["rules"][name]["observed"], abs=1e-4)
    pd.testing.assert_frame_equal(performance.set_index(["strategy", "cost_bps"]), table, atol=2e-6)
    committed = pd.read_csv(RESULTS / "wealth.csv", index_col="month")
    pd.testing.assert_frame_equal(curves, committed, atol=2e-4)
    saved = json.loads((RESULTS / "facts.json").read_text())
    del saved["wealth_sha256"]  # of the committed bytes, checked above without data
    assert facts == saved


def test_combination_study_by_a_second_route():
    """Recomputed from weights and prices, on the short excerpt."""
    close = load_close(EXCERPT)
    study = run.combination_study(run.evaluate(close))
    index, held = close.pct_change(), pd.DataFrame(run.rule_weights(close)).shift(2).dropna()
    traded = held.diff().fillna(held).abs()
    gross = (held - held.mean()).mul(index[held.index], axis=0)
    # The first purchase of the constant is its only cost.
    first = pd.DataFrame(0.0, held.index, held.columns)
    first.iloc[0] = held.mean()
    net = gross - (traded - first) * 5 / 1e4
    for pair, value in study["active_correlation"].items():
        a, b = pair.split(", ")
        assert value == pytest.approx(np.corrcoef(net[a], net[b])[0, 1], abs=1e-4)
    assert len(study["active_correlation"]) == 6
    deviation = net.std() * 252 ** 0.5
    assert study["average_rule_active_volatility"] == pytest.approx(deviation.mean(), abs=1e-6)
    # The combination trades the average weight as one account.
    average = held.mean(axis=1)
    netted = average.diff().fillna(average).abs()
    combined = gross.mean(axis=1) - (netted - first.mean(axis=1)) * 5 / 1e4
    assert study["active_volatility"]["combination"] == pytest.approx(
        combined.std() * 252 ** 0.5, abs=1e-6)
    shares = gross.mean() / 4 / gross.mean(axis=1).mean()
    assert study["share_of_gross_active_mean"] == pytest.approx(shares.to_dict(), abs=1e-4)
    years = len(held) / 252
    saved = (traded.sum().mean() - netted.sum()) * 5 / years
    assert saved > 0
    assert study["cost_saved_by_netting_bps_a_year"] == pytest.approx(saved, abs=0.01)


def test_combination_wording_agrees_with_the_results(table):
    facts = json.loads((RESULTS / "facts.json").read_text())
    study, base = facts["combination"], table.xs(BASE_BPS, level="cost_bps")
    text = frame("Combining about halved the active volatility, but the result is still no clear edge")
    noise, mean = study["active_volatility"], study["gross_active_mean_bps_a_year"]
    assert study["average_rule_active_volatility"] == pytest.approx(
        np.mean([noise[name] for name in RULES]), abs=1e-6)
    assert 0.45 < noise[COMBINATION] / study["average_rule_active_volatility"] < 0.55
    share = study["share_of_gross_active_mean"]
    assert list(share) == RULES and sum(share.values()) == pytest.approx(1, abs=2e-4)
    assert mean[COMBINATION] == pytest.approx(np.mean([mean[name] for name in RULES]), abs=0.01)
    assert "The reversal has by far the largest share" in text
    assert share["reversal"] > 0.5 and max(share, key=share.get) == "reversal"
    # The rounded costs on the slide subtract exactly.
    assert r"\NettedCost~bps a year, against \AverageRuleCost{} for the average" in text
    costs = 1e4 * base["cost"]
    assert study["cost_bps_a_year"] == pytest.approx(costs[COMBINATION], abs=0.01)
    assert study["average_rule_cost_bps_a_year"] == pytest.approx(costs[RULES].mean(), abs=0.01)
    assert round(study["average_rule_cost_bps_a_year"]) - round(study["cost_bps_a_year"]) == round(
        study["cost_saved_by_netting_bps_a_year"]) > 0
    correlation = study["active_correlation"]
    assert "most pairs of active returns correlate near zero or below" in text
    assert sorted(correlation.values())[4] < 0.03
    assert max(correlation, key=correlation.get) == "sma200, vol_target"

    # Trend and volatility target overlap. The periods are checked in the test above.
    assert r"Both hold about \TrendExposure{} on average" in text
    assert [round(base["exposure"][name], 2) for name in ("sma200", "vol_target")] == [0.75, 0.75]
    assert facts["daily_correlation"]["sma200, vol_target"] == pytest.approx(0.78, abs=0.005)
    assert "both beat their constants in the same two, the falls" in text

    # "the rule most exposed to costs"
    assert "came from the reversal, the rule most exposed to costs" in " ".join(SLIDES.split())
    assert base["turnover"][RULES].idxmax() == "reversal"
    choice = frame("The combination is the plain average of all four rules, fixed before its run")
    for needed in [r"\textbf{after the results of the four single rules were known}",
                   r"\textbf{Not independent confirmation.}", r"\textbf{The two weak rules stay in.}",
                   "No other weighting and no version without one of the rules",
                   "time the same single index"]:
        assert needed in choice


def test_direction_of_zero_cash_and_missing_dividends(table):
    text = frame("This is not proof of an edge")
    assert ("flatters the 200-day rule, the volatility target and the combination, which are less"
            " volatile than their constants, and works against the turn of the month and the"
            " reversal, which are more volatile") in text
    assert "We have no dividend data, so this effect is not measured" in text
    assert "all five gaps move towards zero, and none changes sign" in text  # checked below
    base = table.xs(BASE_BPS, level="cost_bps")
    calmer = {name for name, constant in CONSTANT_OF.items()
              if base["volatility"][name] < base["volatility"][constant]}
    assert calmer == {"sma200", "vol_target", COMBINATION}

    # Made-up steady yearly rates, applied day by day on the short excerpt.
    close = load_close(EXCERPT)
    weights, index = run.all_weights(close), close.pct_change()

    def gap(name, cash=0.0, dividend=0.0):
        sharpes = []
        for series in (name, CONSTANT_OF[name]):
            result = run.backtest(close, weights[series], BASE_BPS)
            held = result["held"]
            # Cash earns the rate, which is then subtracted from everything.
            excess = result["net"] + (1 - held) * cash / 252 - cash / 252 + held * dividend / 252
            sharpes.append(excess.mean() / excess.std())
        return sharpes[0] - sharpes[1]

    for name, constant in CONSTANT_OF.items():
        noise = [(weights[s].shift(2) * index).std() for s in (name, constant)]
        sign = 1 if noise[0] < noise[1] else -1
        assert sign * (gap(name) - gap(name, cash=0.03)) > 0  # zero cash flatters the calmer side
        assert sign * (gap(name) - gap(name, dividend=0.02)) < 0  # no dividends: the reverse


def test_readme_results_match_the_committed_files(table):
    readme = " ".join((PROJECT / "README.md").read_text().split())
    facts = json.loads((RESULTS / "facts.json").read_text())
    for name, constant in CONSTANT_OF.items():
        a, b = table.loc[(name, 5)], table.loc[(constant, 5)]
        found = facts["sharpe_gap_bootstrap"]["rules"][name]["intervals"]["21"]
        cells = [LABELS[name], f"{a['return']:.1%} / {b['return']:.1%}",
                 f"{a.sharpe:.2f} / {b.sharpe:.2f}", f"{a.max_drawdown:.1%} / {b.max_drawdown:.1%}",
                 f"{a.turnover:.2f}", f"{1e4 * a.cost:.1f}",
                 *(f"{low:.2f} to {high:.2f}" for low, high in (found["single"], found["bonferroni"])),
                 f"{facts['deflated_sharpe']['rules'][name]['deflated']:.2f}"]
        assert f"| {' | '.join(cells)} |" in readme, name
    study, drift = facts["combination"], facts["omitted_drift_cost_bps_a_year"]
    even = facts["break_even_bps"]
    for needed in [
            f"average volatility of {study['average_rule_active_volatility']:.1%} a year; the"
            f" combination's is {study['active_volatility'][COMBINATION]:.1%}",
            f"Netting saves {study['cost_saved_by_netting_bps_a_year']:.0f} bps a year",
            f"{study['share_of_gross_active_mean']['reversal']:.0%} of its average active return",
            f"below about {even['reversal']['sharpe']:.1f} bps",
            f"lead over its constant ends at about {even[COMBINATION]['return']:.1f} bps on return and"
            f" about {even[COMBINATION]['sharpe']:.1f} bps on Sharpe",
            "It keeps the two rules that trail their constants on Sharpe",
            f"correlate {facts['daily_correlation']['sma200, vol_target']:.2f}",
            f"{drift['vol_target']:.1f} bps a year for the volatility rule and"
            f" {drift['constant_vol_target']:.1f} for its constant",
            f"{drift[COMBINATION]:.1f} for the combination and"
            f" {drift[CONSTANT_OF[COMBINATION]]:.1f} for its constant",
            "after the results of the four rules were known", "is our assumption, not a sourced",
            "zero cash flatters the trend rule, the volatility target and the combination",
            "Missing dividends push the other way"]:
        assert needed in readme, needed


def test_cash_study_by_a_second_route():
    """Zero cash against the cash rate on the excerpt, recomputed from weights and prices."""
    close, monthly = load_close(EXCERPT), load_cash_rate(CASH_EXCERPT)
    monthly = monthly[:"1991-11"]  # the rate ends a month before the prices, as in the full data
    runs = run.evaluate(close)
    before = {key: result.copy() for key, result in runs.items()}
    study = run.cash_study(runs, monthly, close.index, 5)
    for key, result in runs.items():  # weights, costs and headline returns are left alone
        pd.testing.assert_frame_equal(result, before[key])

    counts = close.groupby(close.index.to_period("M")).size()
    kept = close.index[201:][close.index[201:] <= "1991-11-29"]
    assert (study["first_day"], study["last_day"], study["days"]) == (
        str(close.index[201].date()), "1991-11-29", len(kept))
    cash = np.array([(1 + monthly[day.to_period("M")]) ** (1 / counts[day.to_period("M")]) - 1
                     for day in kept])
    assert study["average_rate_a_year"] == pytest.approx(cash.mean() * 252, abs=1e-6)
    index, weights = close.pct_change()[kept].to_numpy(), run.all_weights(close)

    def sharpe(name, rate, dividend=0.0):
        held = weights[name].shift(2)[kept].to_numpy()
        cost = np.abs(np.diff(held, prepend=0)) * 5 / 1e4
        net = held * (index + dividend / 252 - rate) - cost
        return net.mean() / net.std(ddof=1) * 252 ** 0.5

    for name, constant in CONSTANT_OF.items():
        for version, rate in [("zero_cash", 0), ("cash_rate", cash)]:
            assert study[version]["sharpe"][name] == pytest.approx(sharpe(name, rate), abs=1e-4)
            found = study[version]["sharpe_gap_bootstrap"]["rules"][name]
            assert found["observed"] == pytest.approx(sharpe(name, rate) - sharpe(constant, rate),
                                                      abs=1e-4)
            assert list(found["intervals"]) == ["21"]
            assert study[version]["deflated_sharpe"]["rules"][name]["deflated"] is not None
        restored = study["dividend_yield_restoring_zero_cash_gap"][name]
        assert sharpe(name, cash, restored) - sharpe(constant, cash, restored) == pytest.approx(
            sharpe(name, 0) - sharpe(constant, 0), abs=1e-4)


def test_cash_rate_wording_agrees_with_the_results():
    facts = json.loads((RESULTS / "facts.json").read_text())
    cash, readme = facts["cash"], " ".join((PROJECT / "README.md").read_text().split())
    zero, over = cash["zero_cash"], cash["cash_rate"]
    assert (cash["first_day"], cash["last_day"]) == (facts["first_return_day"], "2018-11-30")
    assert facts["last_return_day"] == "2018-12-31"
    text = frame("Over a real cash rate all three leads shrink, and no conclusion changes")
    assert ("The 200-day rule, the volatility target and the combination lead by less; the turn of"
            " the month and the reversal trail by less.") in text
    assert "Every interval still includes zero, and no Deflated Sharpe Ratio reaches" in text
    gaps = {name: [version["sharpe_gap_bootstrap"]["rules"][name]["observed"]
                   for version in (zero, over)] for name in CONSTANT_OF}
    for name, (before, after) in gaps.items():
        assert 0 < after / before < 1  # the same sign, and closer to zero
    leading = ["sma200", "vol_target", COMBINATION]
    assert [name for name, (_, after) in gaps.items() if after > 0] == leading
    for version in (zero, over):
        assert version["sharpe_gap_bootstrap"]["trials"] == version["deflated_sharpe"]["trials"] == 5
        for name in CONSTANT_OF:
            for low, high in version["sharpe_gap_bootstrap"]["rules"][name]["intervals"]["21"].values():
                assert low < 0 < high
            assert version["deflated_sharpe"]["rules"][name]["deflated"] < 0.95
        assert -0.001 < version["deflated_sharpe"]["rules"]["vol_target"]["daily_active_sharpe"] < 0
    assert "its average daily net return is slightly below its constant's" in readme

    for name, constant in CONSTANT_OF.items():
        found = over["sharpe_gap_bootstrap"]["rules"][name]["intervals"]["21"]
        pairs = [(zero["sharpe"][s], over["sharpe"][s]) for s in (name, constant)] + [gaps[name]]
        cells = [LABELS[name], *(f"{a:.2f} → {b:.2f}" for a, b in pairs),
                 *(f"{low:.2f} to {high:.2f}" for low, high in (found["single"], found["bonferroni"])),
                 f"{over['deflated_sharpe']['rules'][name]['deflated']:.2f}",
                 f"{cash['dividend_yield_restoring_zero_cash_gap'][name]:.1%}"]
        assert f"| {' | '.join(cells)} |" in readme, name
    assert f"on the same {cash['days']:,} days" in readme

    # Arithmetic, a sensitivity and its limits are labelled as such, in both places.
    for words, places in [("arithmetic, not measured dividends", (text, readme)),
                          ("ot a new trial", (text, readme)),
                          ("nothing was chosen from", (text, readme)),
                          (r"$N$ stays at \LedgerTrials", (text,)), ("N stays 5", (readme,)),
                          ("does not say which instrument", (" ".join(SLIDES.split()), readme)),
                          ("Ken French", (SLIDES, readme))]:
        assert all(words in place for place in places), words
    for stale in ["did not measure the net effect", "net effect was not measured"]:
        assert stale not in readme and stale not in " ".join(SLIDES.split())
    combining = frame("Combining about halved the active volatility, but the result is still no clear edge")
    assert r"``Net'': after \BaseCost~bps of cost. Means and shares are before costs" in combining
    assert "Net means" not in SLIDES
    assert "Only the cash-rate slide stops a month earlier" in frame("Each decision is traded one close later")
