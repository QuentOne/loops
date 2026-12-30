import json
import re
import shutil
from pathlib import Path

import pandas as pd
import pytest

import run
from lab import ledger
from lab.data import SOURCES, load_close, load_raw, raw_path, reconcile
from lab.report import render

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
    assert len(ledger.read(run.RESULTS / "ledger.csv")) == 3


def test_committed_ledger_has_no_duplicates():
    rows = [tuple(row.values()) for row in ledger.read(RESULTS / "ledger.csv")]
    assert len(rows) == len(set(rows)) == 3


def test_all_series_share_the_same_days():
    runs = run.evaluate(load_close(EXCERPT))
    first = runs["sma200", 0].index
    assert len(runs) == 12
    assert all(result.index.equals(first) for result in runs.values())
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


def test_slides_contain_no_typed_result():
    body = SLIDES.split(r"\begin{document}")[1]
    body = re.sub(r"\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}", "", body, flags=re.S)
    body = re.sub(r"\d*\.\d+(em|\\\w+)", "", body)  # lengths
    assert re.findall(r"\d*\.\d+|\d\s*\\%", body) == []


def test_slide_wording_agrees_with_the_results(table):
    facts = json.loads((RESULTS / "facts.json").read_text())
    rule, hold, constant = (table.loc[name] for name in ["sma200", "buy_and_hold", "constant"])
    assert list(rule.index) == list(hold.index) == list(constant.index) == [0, 5, 10, 20]
    assert (rule["return"] < hold["return"]).all()  # gave up return
    assert rule.loc[5, "max_drawdown"] / hold.loc[5, "max_drawdown"] < 0.5  # more than halved
    assert (rule["return"] > constant["return"]).tolist() == [True, True, True, False]
    assert (rule["sharpe"] > constant["sharpe"]).all()
    assert (rule["sharpe"] > hold["sharpe"]).all()
    assert abs(facts["sharpe_gap_t"]) < 1  # chance could easily produce it
    # Ahead of the constant position in two bear markets, behind in between.
    curves = pd.read_csv(RESULTS / "wealth.csv", index_col="month")
    turns = ["1990-10", "2000-08", "2002-12", "2007-09", "2009-03", "2018-12"]
    relative = (curves["sma200"] / curves["constant"])[turns]
    assert (relative.diff().dropna() > 0).tolist() == [False, True, False, True, False]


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
    performance, facts, _ = run.summarise(run.evaluate(close))
    facts["reconciliation"] = reconcile(close, load_raw("arch"))
    pd.testing.assert_frame_equal(performance.set_index(["strategy", "cost_bps"]), table, atol=2e-6)
    assert facts == json.loads((RESULTS / "facts.json").read_text())
