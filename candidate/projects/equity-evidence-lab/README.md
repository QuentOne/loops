# Equity evidence lab

The data and backtest engine for a future multi-strategy equity study, tried out
on one fixed rule: hold the S&P 500 while it closes above its 200-day average,
otherwise hold cash. It makes **no claim of an edge**. The slides (`main.tex`)
give the results and their limits.

## Rebuild

```
python3 -m pip install -r requirements.txt pytest
python3 run.py
```

`run.py` downloads the data if it is missing (by calling `fetch_data.py`) and
rewrites everything in `results/`. Then check it and build the slides:

```
python3 -m pytest -q
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
```

The tests run from this folder or from the repository root, and need no downloaded
data. One of them builds the slides in a temporary folder with `latexmk`, or with
`tectonic` if `latexmk` is missing (`tectonic` may download TeX files); it is skipped
if neither is installed. Another recomputes the committed results from the full data,
and is skipped until the data has been downloaded.

## Data

| | Main series | Cross-check |
|---|---|---|
| PyPI package | skfolio 1.18.8 | arch 9.0.0 |
| File | `skfolio/datasets/data/sp500_index.csv.gz` | `arch/data/sp500/sp500.csv.gz` |
| Dates in file | 1990-01-02 to 2022-12-28 | 1999-01-04 to 2018-12-31 |
| Dates used | to 2018-12-31 | all |
| Column | `SP500` (close) | `Close` |
| SHA-256 | `894c34431c284f86aa64a467e176e2a3c9b697c857eb9ab35006c2dd55d3fdf2` | `1e028cbb9c400cc018c816ccc439b33c919387e726c3ed5ca2c05c82746059de` |
| Limits | Price only, no dividends; an index, not tradable; the package does not document the original source | Same; no check on 1990-1998, and may share the main series' origin |

The downloaded files are not committed. `tests/data/sp500_1990_1991.csv` is a short
excerpt of the main series for the tests.

**Holdout.** Development ends on 2018-12-31. The loader skips later rows by date,
before reading their prices, and has no option to include them. The seal is a
procedure, not a blind test: 2019-2022 is known history, and the holdout's last
close (2022-12-28) was displayed once while checking file dates, before the rule
was fixed. After it was fixed, the loader's date filter was briefly disabled during
a check of the tests, and a test loaded, and probably computed on, the later rows in
memory. In that check no later value was shown, saved or used to choose anything.

## Conventions

- A weight decided at close *t* is traded at close *t+1* and earns the return from
  *t+1* to *t+2*. Weights are 0 to 1, and cash earns zero.
- Cost is basis points times the absolute weight change, including the first
  purchase. It is charged to the return that follows the trade. There is no closing
  sale at the end, and daily rebalancing of the constant position is not charged.
- All series start on the same day, once 200 closes exist and the first decision
  has been traded.
- Annual figures use 252 days. Return is compound. Sharpe is the mean daily net
  return over its standard deviation, times the square root of 252, with no cash
  rate subtracted.
- The constant position equals the rule's average exposure over the whole sample.
  It is known only in hindsight.

## Files

- `lab/data.py`: pinned sources, sealed loader, comparison of the two files
- `lab/engine.py`: signal, delay, costs and measures
- `lab/ledger.py`, `results/ledger.csv`: one row per configuration run
- `lab/report.py`, `results/numbers.tex`: every number used on the slides
- `results/performance.csv`, `facts.json`, `wealth.csv`: the results themselves
