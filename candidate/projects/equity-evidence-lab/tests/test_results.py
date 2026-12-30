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
from lab.data import SOURCES, load_close, load_raw, raw_path, reconcile
from lab.report import BASE_BPS, CONSTANT_OF, PERIODS, period_growth, render

PROJECT = Path(__file__).parents[1]
RESULTS = PROJECT / "results"
EXCERPT = PROJECT / "tests" / "data" / "sp500_1990_1991.csv"
SLIDES = (PROJECT / "main.tex").read_text()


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
    monkeypatch.setattr(run, "load_raw", lambda name: load_close(EXCERPT))
    run.main()
    first = {path.name: path.read_bytes() for path in run.RESULTS.iterdir()}
    run.main()
    assert {path.name: path.read_bytes() for path in run.RESULTS.iterdir()} == first
    assert len(ledger.read(run.RESULTS / "ledger.csv")) == 9


def test_a_window_change_is_recorded_for_every_series(tmp_path, monkeypatch):
    # The window sets the start day of every series, so each needs a new row.
    # Made-up prices. An earlier version ran the 100-day window on the 1990-1991
    # excerpt, and checked only the ledger rows; the slides disclose it.
    steps = np.random.default_rng(0).normal(0, 0.01, 500) + 0.01 * np.sin(np.arange(500) / 8)
    made_up = pd.Series(100 * np.cumprod(1 + steps), pd.bdate_range("1990-01-02", periods=500))
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(run, "raw_path", lambda name: EXCERPT)
    monkeypatch.setattr(run, "load_raw", lambda name: made_up)
    run.main()
    monkeypatch.setattr(run, "WINDOW", 100)
    run.main()
    rules = [row["rule"] for row in ledger.read(run.RESULTS / "ledger.csv")]
    assert len(rules) == 18 and rules[:9] == rules[9:]
    # The old window's trial still counts, and its missing Sharpe ratio is not ignored.
    facts = json.loads((run.RESULTS / "facts.json").read_text())
    assert facts["sharpe_gap_bootstrap"]["trials"] == 8
    assert facts["deflated_sharpe"]["daily_hurdle"] is None


def test_committed_ledger_has_one_current_row_per_configuration():
    book = ledger.read(RESULTS / "ledger.csv")
    rows = [tuple(row.values()) for row in book]
    assert len(rows) == len(set(rows))
    # One trial per rule and one constant exposure for each: no other variant.
    assert [(row["role"], row["rule"]) for row in book] == [
        ("trial", "close above moving average"), ("benchmark", "buy and hold"),
        ("benchmark", "constant exposure"),
        ("trial", "turn of the month"), ("benchmark", "constant exposure"),
        ("trial", "short-term index reversal"), ("benchmark", "constant exposure"),
        ("trial", "monthly volatility target"), ("benchmark", "constant exposure")]
    assert ledger.count_trials(RESULTS / "ledger.csv") == 4
    assert all(str(run.WINDOW) in row["parameters"] for row in book)


def test_all_series_share_the_same_days():
    runs = run.evaluate(load_close(EXCERPT))
    first = runs["sma200", 0].index
    assert len(runs) == 36  # four rules, their constants and buy and hold, at four costs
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
    assert (table.groupby("strategy").size() == 4).all() and len(table) == 36
    hold = table.loc["buy_and_hold"]
    trend, turn, reversal, vol = ((table.loc[a], table.loc[b]) for a, b in CONSTANT_OF.items())

    def lead(pair, field):  # the costs, in bps, at which the rule is above its constant
        return [bps for bps in run.COSTS_BPS if pair[0][field][bps] > pair[1][field][bps]]

    assert r"200-day trend: \TrendSharpe{} against \TrendConstantSharpe{} (ahead)" in SLIDES
    assert r"Turn of the month: \TurnSharpe{} against \TurnConstantSharpe{} (behind)" in SLIDES
    assert r"Reversal: \ReversalSharpe{} against \ReversalConstantSharpe{} (behind)" in SLIDES
    assert r"Volatility target: \VolSharpe{} against \VolConstantSharpe{} (ahead)" in SLIDES
    sharpe = r"At \BaseCost~bps two of the four rules beat their constant exposures on Sharpe"
    assert BASE_BPS == 5
    assert lead(trend, "sharpe") == [0, 5, 10, 20]
    assert lead(reversal, "sharpe") == [0]
    assert lead(turn, "sharpe") == []
    assert lead(vol, "sharpe") == [0, 5, 10, 20]
    costs = frame(r"At \HighCost~bps only the volatility target still beat its constant exposure"
                  " on return")
    assert ("the 200-day rule and the volatility target led at every cost shown, the reversal only"
            " at zero cost and the turn of the month at none") in costs
    assert "At zero cost all four rules returned more than their constant exposures" in costs
    assert r"At \MidCost~bps the 200-day rule and the volatility target still did" in costs
    assert lead(vol, "return") == [0, 5, 10, 20]
    assert lead(trend, "return") == [0, 5, 10]
    assert lead(reversal, "return") == [0, 5]
    assert lead(turn, "return") == [0]
    assert r"At \HighCost~bps the turn of the month and the reversal lost money" in costs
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
    assert ("\\textbf{200-day rule and volatility target} returned more than their constants, at"
            " lower volatility and with shallower worst drawdowns, but less than buy and"
            " hold") in text
    for rule, constant in (trend, vol):
        assert constant["return"][5] < rule["return"][5] < hold["return"][5]
        assert rule["volatility"][5] < constant["volatility"][5]
        assert rule["max_drawdown"][5] > constant["max_drawdown"][5]

    text = frame(r"Turn of the month and reversal lose their return lead below \MidCost~bps")
    assert "``None'': behind even at zero cost" in text
    # Break-even costs are found by varying the cost, so "all net of 5 bps" would be wrong.
    assert (r"\LastReturnDay. Correlations and t-statistics are net of \BaseCost~bps; the"
            " t-statistics treat days as independent") in text
    assert text.count("net of") == 1
    assert all(0 < facts["break_even_bps"][name]["return"] < 10
               for name in ("turn_of_month", "reversal"))
    assert all(facts["break_even_bps"][name]["return"] > 10 for name in ("sma200", "vol_target"))
    numbers = (RESULTS / "numbers.tex").read_text()
    assert r"\newcommand{\MidCost}{10}" in numbers and r"\newcommand{\HighCost}{20}" in numbers


def test_interval_and_deflated_sharpe_wording_agrees_with_the_results(table):
    facts = json.loads((RESULTS / "facts.json").read_text())
    bootstrap, deflated = facts["sharpe_gap_bootstrap"], facts["deflated_sharpe"]
    trials = ledger.count_trials(RESULTS / "ledger.csv")
    assert bootstrap["trials"] == deflated["trials"] == trials == 4
    base = table.xs(BASE_BPS, level="cost_bps")

    frame("No edge is shown: every interval for the Sharpe gap includes zero")
    shown = frame("For all four rules the Sharpe gap could be zero, above it or below it")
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

    # "The volatility target comes closest": the highest lower end, at every block length.
    assert r"but even its \IntervalLevel{} intervals reach below zero" in shown
    for block in ("21", "5", "63"):
        for kind in ("single", "bonferroni"):
            ends = {name: rule["intervals"][block][kind] for name, rule in bootstrap["rules"].items()}
            assert max(ends, key=lambda name: ends[name][0]) == "vol_target"
            # Also closer to zero than any end of the others, on either side.
            assert min(ends, key=lambda name: min(-ends[name][0], ends[name][1])) == "vol_target"

    text = frame(r"No rule reaches the usual \DeflatedMark{} mark on the Deflated Sharpe Ratio")
    rules, hurdle = deflated["rules"], deflated["daily_hurdle"]
    assert all(rule["deflated"] < 0.95 for rule in rules.values())
    assert r"\textbf{200-day rule, turn of the month and volatility target:} below the hurdle" in text
    assert r"\textbf{Reversal:} above the hurdle" in text
    assert [name for name in rules if rules[name]["daily_active_sharpe"] > hurdle] == ["reversal"]
    assert "Its average daily return was higher than its constant's, but so was its volatil" in text
    assert rules["reversal"]["daily_active_sharpe"] > 0
    assert base["volatility"]["reversal"] > base["volatility"]["constant_reversal"]
    assert "ranks last here but has the largest Sharpe gap" in text
    assert "Its gap comes almost entirely from lower volatility" in text
    scores = {name: rule["deflated"] for name, rule in rules.items()}
    gaps = {name: rule["observed"] for name, rule in bootstrap["rules"].items()}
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


def test_readme_results_match_the_committed_files(table):
    readme = " ".join((PROJECT / "README.md").read_text().split())
    facts = json.loads((RESULTS / "facts.json").read_text())
    rule, constant = table.loc[("vol_target", 5)], table.loc[("constant_vol_target", 5)]
    found = facts["sharpe_gap_bootstrap"]["rules"]["vol_target"]
    low, high = found["intervals"]["21"]["single"]
    wide_low, wide_high = found["intervals"]["21"]["bonferroni"]
    drift = facts["omitted_drift_cost_bps_a_year"]
    for needed in [
            f"Sharpe ratio of {rule.sharpe:.2f} against {constant.sharpe:.2f}",
            f"{rule['return']:.1%} a year against {constant['return']:.1%}",
            f"{rule.max_drawdown:.1%} against {constant.max_drawdown:.1%}",
            f"turnover of {rule.turnover:.2f} a year costs {1e4 * rule.cost:.1f} bps a year",
            f"gap of {found['observed']:.2f} has a 95% interval of {low:.2f} to {high:.2f}"
            f" ({wide_low:.2f} to {wide_high:.2f} with Bonferroni)",
            f"Deflated Sharpe Ratio is {facts['deflated_sharpe']['rules']['vol_target']['deflated']:.2f}",
            f"{drift['vol_target']:.1f} bps a year for the volatility rule and"
            f" {drift['constant_vol_target']:.1f} for its constant"]:
        assert needed in readme, needed


def test_omitted_drift_cost_is_shown():
    text = frame(r"At \HighCost~bps only the volatility target still beat its constant exposure"
                 " on return")
    for needed in [r"\textbf{Omitted from every result.}", r"\VolDrift~bps a year for the volatility",
                   r"\VolConstantDrift{} for its constant", r"at most \LargestDrift{} for any constant"]:
        assert needed in text
    drift = json.loads((RESULTS / "facts.json").read_text())["omitted_drift_cost_bps_a_year"]
    assert list(drift) == ["vol_target", *CONSTANT_OF.values()]
    assert max(drift, key=drift.get) in CONSTANT_OF.values()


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
            r"\LedgerTrials{} trials, one per rule",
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
    text = frame("All four trailed their constants on return, March 2009 to December 2018")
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
    pd.testing.assert_frame_equal(performance.set_index(["strategy", "cost_bps"]), table, atol=2e-6)
    committed = pd.read_csv(RESULTS / "wealth.csv", index_col="month")
    pd.testing.assert_frame_equal(curves, committed, atol=2e-4)
    saved = json.loads((RESULTS / "facts.json").read_text())
    del saved["wealth_sha256"]  # of the committed bytes, checked above without data
    assert facts == saved
