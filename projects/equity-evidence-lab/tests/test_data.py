import gzip
import hashlib
import zipfile
from pathlib import Path

import pandas as pd
import pytest

import fetch_data
from lab import data
from lab.data import SOURCES, check_sha256, load_cash_rate, load_close, reconcile

EXCERPT = Path(__file__).parent / "data" / "sp500_1990_1991.csv"

# The later rows are invented for this test. They are not market data.
REAL_ROW = "2018-12-31,2506.85\n"
MADE_UP_LATER_ROWS = "2019-01-01,777777\n2019-01-02,MADE-UP\n2099-12-31,-1\n"


@pytest.mark.parametrize("compressed", [False, True])
def test_loader_drops_later_rows_without_reading_their_price(tmp_path, capsys, compressed):
    text = "Date,SP500\n" + REAL_ROW + MADE_UP_LATER_ROWS
    path = tmp_path / ("prices.csv.gz" if compressed else "prices.csv")
    path.write_bytes(gzip.compress(text.encode()) if compressed else text.encode())
    # "MADE-UP" and -1 would raise if any later price were parsed or checked.
    close = load_close(path)
    assert close.to_dict() == {pd.Timestamp("2018-12-31"): 2506.85}
    printed = capsys.readouterr()
    assert printed.out == printed.err == ""


def test_loader_reads_the_second_date_format(tmp_path):
    path = tmp_path / "prices.csv"
    path.write_text("Date,Open,Close\n1/4/1999,1229.22998,1228.099976\n"
                    "12/31/2018,2498.939941,2506.850098\n1/2/2019,1,MADE-UP\n")
    close = load_close(path, "Close", "%m/%d/%Y")
    assert list(close) == [1228.099976, 2506.850098]
    assert close.index[-1] == pd.Timestamp("2018-12-31")


def test_cash_rate_is_read_in_percent_and_sealed_after_2018(tmp_path):
    path = tmp_path / "rates.csv"
    # The rows after 2018 are invented: reading "MADE-UP" would raise.
    path.write_text("Date,Mkt-RF,RF\n201811,1.69,0.18\n201812,1,0.2\n201901,1,MADE-UP\n")
    rate = load_cash_rate(path)
    assert rate.index.astype(str).tolist() == ["2018-11", "2018-12"]
    assert rate.tolist() == pytest.approx([0.0018, 0.002])


@pytest.mark.parametrize("rows", ["199001,-99.99\n", "199001,57\n", "199001,nan\n",
                                  "199002,0.57\n199001,0.57\n", "199001,0.5\n199001,0.5\n"])
def test_cash_rate_rejects_bad_rows(tmp_path, rows):
    path = tmp_path / "rates.csv"
    path.write_text("Date,RF\n" + rows)
    with pytest.raises(ValueError):
        load_cash_rate(path)


@pytest.mark.parametrize("rows", [
    "1990-01-03,358.76\n1990-01-02,359.69\n",
    "1990-01-02,359.69\n1990-01-02,359.69\n",
    "1990-01-02,0\n",
    "1990-01-02,nan\n",
])
def test_loader_rejects_bad_rows(tmp_path, rows):
    path = tmp_path / "prices.csv"
    path.write_text("Date,SP500\n" + rows)
    with pytest.raises(ValueError):
        load_close(path)


def test_only_the_pinned_bytes_pass_the_hash_check():
    for name in SOURCES:
        with pytest.raises(ValueError, match="SHA-256"):
            check_sha256(b"not the pinned file", name)


# Readable by the loader, so only the hash check can refuse it.
TAMPERED = {"skfolio": b"Date,SP500\n1990-01-02,359.70\n",
            "arch": b"Date,Close\n1/4/1999,1228.2\n",
            "french": b"Date,Mkt-RF,RF\n199001,-7.85,0.58\n"}


@pytest.mark.parametrize("name", list(SOURCES))
def test_load_raw_refuses_a_tampered_file(tmp_path, monkeypatch, name):
    monkeypatch.setattr(data, "RAW_DIR", tmp_path)
    content = gzip.compress(TAMPERED[name])
    data.raw_path(name).write_bytes(content)
    with pytest.raises(ValueError, match="SHA-256"):
        data.load_raw(name)
    # The same file loads once its hash is the pinned one.
    monkeypatch.setitem(SOURCES[name], "sha256", hashlib.sha256(content).hexdigest())
    assert len(data.load_raw(name)) == 1


@pytest.mark.parametrize("name", list(SOURCES))
def test_fetch_does_not_keep_a_tampered_file(tmp_path, monkeypatch, name):
    def fake_download(command, check):
        wheel = Path(command[command.index("--dest") + 1]) / "package.whl"
        with zipfile.ZipFile(wheel, "w") as archive:
            archive.writestr(SOURCES[name]["member"], gzip.compress(TAMPERED[name]))

    monkeypatch.setattr(fetch_data.subprocess, "run", fake_download)
    monkeypatch.setattr(data, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(fetch_data, "RAW_DIR", tmp_path / "raw")
    with pytest.raises(ValueError, match="SHA-256"):
        fetch_data.fetch(name)
    assert not (tmp_path / "raw").exists()


def test_readme_source_table_matches_the_pins():
    readme = (Path(__file__).parents[1] / "README.md").read_text()
    for source in SOURCES.values():
        assert f"{source['package']} {source['version']}" in readme
        assert source["member"] in readme and source["sha256"] in readme


def test_reconcile_finds_the_largest_gap_and_unmatched_days():
    close = load_close(EXCERPT)
    other = close.iloc[10:].copy()
    other.iloc[5] += 0.25
    other = other.drop(other.index[20])
    result = reconcile(close, other)
    assert result["start"] == str(close.index[10].date())
    assert result["common_days"] == len(close) - 11
    assert result["days_in_one_source_only"] == 1
    assert result["max_gap_points"] == 0.25
    assert result["max_gap_date"] == str(close.index[15].date())
    assert result["max_gap_bps"] == round(0.25 / (close.iloc[15] + 0.25) * 1e4, 4)


def test_reconcile_dates_a_repeated_largest_gap_by_its_first_day():
    close = load_close(EXCERPT)
    other = close.copy()
    other.iloc[7] += 0.25
    other.iloc[9] += 0.25 + 1e-9  # the same gap once rounded, as reported
    assert reconcile(close, other)["max_gap_date"] == str(close.index[7].date())
