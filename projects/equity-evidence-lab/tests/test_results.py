import hashlib
import json
import re
import shutil
from pathlib import Path

import pandas as pd
import pytest

import run
from lab import ledger
from lab.data import SOURCES, load_close, load_raw, raw_path, reconcile
from lab.report import (BASE_BPS, CONSTANT_OF, PERIODS, months_ahead_outside_falls,
                        period_growth, render)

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
    assert len(ledger.read(run.RESULTS / "ledger.csv")) == 7


def test_a_window_change_is_recorded_for_every_series(tmp_path, monkeypatch):
    # The window sets the start day of every series, so each needs a new row.
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(run, "raw_path", lambda name: EXCERPT)
    monkeypatch.setattr(run, "load_raw", lambda name: load_close(EXCERPT))
    run.main()
    monkeypatch.setattr(run, "WINDOW", 100)
    run.main()
    rules = [row["rule"] for row in ledger.read(run.RESULTS / "ledger.csv")]
    assert len(rules) == 14 and rules[:7] == rules[7:]


def test_committed_ledger_has_one_current_row_per_configuration():
    book = ledger.read(RESULTS / "ledger.csv")
    rows = [tuple(row.values()) for row in book]
    assert len(rows) == len(set(rows))
    # One trial per rule and one constant exposure for each: no other variant.
    assert [(row["role"], row["rule"]) for row in book] == [
        ("trial", "close above moving average"), ("benchmark", "buy and hold"),
        ("benchmark", "constant exposure"),
        ("trial", "turn of the month"), ("benchmark", "constant exposure"),
        ("trial", "short-term index reversal"), ("benchmark", "constant exposure")]
    assert all(str(run.WINDOW) in row["parameters"] for row in book)


def test_all_series_share_the_same_days():
    runs = run.evaluate(load_close(EXCERPT))
    first = runs["sma200", 0].index
    assert len(runs) == 28  # three rules, their constants and buy and hold, at four costs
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


# Whole numbers that define something. Everything else must be a macro.
DEFINITIONS = [r"S\&P 500", "200-day", "200 closes", "$t+1$", "$t+2$", r"\sqrt{252}", "252 days",
               "4r_t+3r_{t-1}+2r_{t-2}+r_{t-3}<0", "1(4)", "64(2)", "132(1)",
               *(f"{bps}~bps" for bps in run.COSTS_BPS)]


def typed_numbers(slides):
    """Numbers typed into the text, apart from definitions, dates and years."""
    text = slides[slides.index(r"\title{"):]
    text = re.sub(r"\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}", "", text, flags=re.S)
    text = re.sub(r"\d*\.?\d+(em|pt|\\\w+)|\\(multicolumn|arraystretch\})\{[\d.]+\}", "",
                  text)  # lengths, layout
    for phrase in DEFINITIONS:
        text = re.sub(r"(?<![\d.])" + re.escape(phrase), "", text)
    months = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
    text = re.sub(rf"\b\d\d? (?:{months})[a-z]* (?=\d{{4}}\b)", "", text)
    text = re.sub(r"\b(19[89]\d|1926|20[012]\d)(?!\d|\.\d|,\d|\s*\\%)", "", text)
    return re.findall(r"\d[\d.,]*", text)


def test_slides_contain_no_typed_result():
    assert typed_numbers(SLIDES) == []


@pytest.mark.parametrize("typed", [
    "traded 190 times", "traded 1,838 times", "exposure of 75\\%", "a return of $7$", "0.63",
    "breaks even at 7~bps", "breaks even at 24.10~bps", "3 trials", "ahead in 175 of the months"])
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
    assert (table.groupby("strategy").size() == 4).all() and len(table) == 28
    hold = table.loc["buy_and_hold"]
    trend, turn, reversal = ((table.loc[a], table.loc[b]) for a, b in CONSTANT_OF.items())

    def lead(pair, field):  # the costs, in bps, at which the rule is above its constant
        return [bps for bps in run.COSTS_BPS if pair[0][field][bps] > pair[1][field][bps]]

    assert r"200-day trend: \TrendSharpe{} against \TrendConstantSharpe{} (ahead)" in SLIDES
    assert r"Turn of the month: \TurnSharpe{} against \TurnConstantSharpe{} (behind)" in SLIDES
    assert r"Reversal: \ReversalSharpe{} against \ReversalConstantSharpe{} (behind)" in SLIDES
    assert r"{At \BaseCost~bps neither new rule beat its constant on Sharpe; no edge is" in SLIDES
    sharpe = "At \\BaseCost~bps only the 200-day rule beat its constant exposure on Sharpe"
    assert BASE_BPS == 5
    assert lead(trend, "sharpe") == [0, 5, 10, 20]
    assert lead(reversal, "sharpe") == [0]
    assert lead(turn, "sharpe") == []
    costs = frame(r"At 10~bps only the 200-day rule beat its constant on return;"
                  r" at \HighCost~bps none did")
    assert ("the 200-day rule led at every cost shown, the reversal only at zero cost and the"
            " turn of the month at none") in costs
    assert "At zero cost all three rules returned more than their constant exposures" in costs
    assert lead(trend, "return") == [0, 5, 10]
    assert lead(reversal, "return") == [0, 5]
    assert lead(turn, "return") == [0]
    assert r"At \HighCost~bps both new rules lost money" in costs
    assert turn[0]["return"][20] < 0 and reversal[0]["return"][20] < 0

    text = frame(sharpe)
    assert ("returned slightly less than its constant exposure, with more than twice the"
            " volatility and a deeper worst drawdown") in text
    assert 0 < (turn[1]["return"] - turn[0]["return"])[5] < 0.002
    assert (turn[0]["volatility"] / turn[1]["volatility"])[5] > 2
    assert ("returned more than its constant exposure, but at higher volatility, a lower Sharpe"
            " and a deeper worst drawdown") in text
    assert reversal[0]["volatility"][5] > reversal[1]["volatility"][5]
    for rule, constant in (turn, reversal):
        assert rule["max_drawdown"][5] < constant["max_drawdown"][5]
    assert "returned less than buy and hold, with less than half the worst drawdown" in text
    assert (trend[0]["return"] < hold["return"]).all()
    assert (trend[0]["max_drawdown"] / hold["max_drawdown"] < 0.5).all()

    text = frame("Both new rules lose their return lead over constant exposure below 10~bps")
    assert "``None'': behind even at zero cost" in text
    assert all(0 < facts["break_even_bps"][name]["return"] < 10
               for name in ("turn_of_month", "reversal"))
    # Chance could easily produce every gap: far from the usual two-sided 5% level.
    assert "small enough for chance alone to produce" in " ".join(SLIDES.split())
    assert all(abs(t) < 1.5 for t in facts["sharpe_gap_t"].values())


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
            "McConnell and Xu (data to 2005) and Baltussen, van Bekkum and Da (published in 2019)"
            " used years inside our sample",
            "Calendar assumed known", "We saw only abstracts and search summaries",
            r"\LedgerTrials{} trials, one per rule",
            r"index points, first reached on \MaxGapDate."]:
        assert needed in text
    assert r"\newcommand{\MaxGapDate}{5~December 2014}" in (RESULTS / "numbers.tex").read_text()


def test_period_slide_says_only_what_the_monthly_series_shows():
    assert ("{Net over each period, the 200-day rule beat its constant exposure in two falls"
            " and trailed in the other three}") in SLIDES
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
    assert (growth["sma200"][ahead] < 1).all()  # "still lost money in both falls"

    # The month count, recounted from monthly returns.
    start = pd.DataFrame(1.0, index=["start"], columns=curves.columns)
    monthly = pd.concat([start, curves]).pct_change().iloc[1:]
    inside = [month for i in (1, 3) for month in curves.loc[months[i][0]:months[i][1]].index]
    other = monthly.drop(index=inside)
    count = int((other["sma200"] > other["constant"]).sum())
    assert months_ahead_outside_falls(curves) == (count, len(other))
    assert 0 < count < len(other)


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
    performance, facts, curves = run.summarise(run.evaluate(close))
    facts["break_even_bps"] = run.break_even_costs(close)
    facts["reconciliation"] = reconcile(close, load_raw("arch"))
    pd.testing.assert_frame_equal(performance.set_index(["strategy", "cost_bps"]), table, atol=2e-6)
    committed = pd.read_csv(RESULTS / "wealth.csv", index_col="month")
    pd.testing.assert_frame_equal(curves, committed, atol=2e-4)
    saved = json.loads((RESULTS / "facts.json").read_text())
    del saved["wealth_sha256"]  # of the committed bytes, checked above without data
    assert facts == saved
