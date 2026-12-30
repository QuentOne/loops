# Equity evidence lab

The data and backtest engine for a future multi-strategy equity study, with four
fixed rules that split money between the S&P 500 and cash. It makes **no claim of an
edge**. The slides (`main.tex`) give the results, the sources and their limits.

| Rule | Hold the index |
|---|---|
| 200-day trend | while it closes above its 200-day average |
| Turn of the month | for the returns of the last trading day of a month and the first three of the next |
| Short-term reversal | if 4r(t) + 3r(t-1) + 2r(t-2) + r(t-3) < 0 at close *t* |
| Volatility target | with weight min(1, 10% / volatility), decided at the close of each month's first trading day; volatility is the standard deviation of the last 21 daily returns times √252 |

All four follow published ideas. Each has one variant, fixed before its first run.
The slides name the papers, what we could not confirm in them, and the papers that
used years inside this sample.

Net of 5 bps, October 1990 to December 2018, every bootstrap interval for the Sharpe gap
between a rule and its constant exposure includes zero, and no rule reaches 0.95 on the
Deflated Sharpe Ratio. The intervals are wide, so this is not proof of no effect either.

**Volatility target.** It came closest to a clear lead, but does not show one. Net of 5 bps
it had a Sharpe ratio of 0.65 against 0.52 for its constant exposure, a return of 6.5% a year
against 6.1%, and a worst drawdown of -32.2% against -45.5%. Its turnover of 1.64 a year costs
8.2 bps a year. The Sharpe gap of 0.13 has a 95% interval of -0.02 to 0.28 (-0.06 to 0.32 with
Bonferroni). Its Deflated Sharpe Ratio is 0.31, the lowest of the four: the gap comes almost
entirely from lower volatility, with hardly any extra average return.

It is a simplified long-only variant of volatility targeting, not a replication. The target,
window and timing were fixed before its first run, and it uses no leverage. The papers, of
which we saw only search extracts, not the full texts:

- [Moreira and Muir (2017)](https://doi.org/10.1111/jofi.12513): US market from 1926, monthly
  weights from the inverse of the previous month's realised variance.
- [Harvey, Hoyle, Korgaonkar, Rattray, Sargaison and Van Hemert (2018)](https://doi.org/10.3905/jpm.2018.45.1.014):
  a 10% target, exponentially weighted volatility, data to 2017.
- [Cederburg, O'Doherty, Wang and Yan (2020)](https://doi.org/10.1016/j.jfineco.2020.04.015):
  of 103 strategies, 53 had a higher Sharpe ratio when managed for volatility, 8 significantly.
  We did not confirm its sample years.

The first two used years inside this sample, so this test is not independent of them.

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
| Package's description | "daily adjusted closing prices" | "OHLC, adjusted close and the trading volume" |
| Original source | Not named by the package | Not named by the package |
| Limits | Price only, no dividends; an index, not tradable; the package's own caution below | Price only, no dividends; an index, not tradable; no check on 1990-1998; may share the main series' origin |

**The main file is example data, not an authority.** skfolio's docstring says it is
"provided solely for testing and example purposes. It is a stale dataset and does not
reflect current or accurate market prices", and that it "should not be relied upon as
authoritative market data". What supports it here is the second file: over 1999-2018
both have the same 5,031 days and no close differs by more than 0.00012 index points
(`results/facts.json`). In arch, `Close` and `Adj Close` are equal on every row, so
"adjusted" makes no difference in those years. Nothing here checks 1990-1998.

The downloaded files are not committed. `tests/data/sp500_1990_1991.csv` is a short
excerpt of the main series for the tests.

**Holdout.** Development ends on 2018-12-31. The loader skips later rows by date,
before reading their prices, and has no option to include them. The seal is a
procedure, not a blind test: 2019-2022 is known history, and the holdout's last
close (2022-12-28) was displayed once while checking file dates, before any rule
was fixed. After the 200-day rule was fixed, the loader's date filter was briefly
disabled during a check of the tests, and a test loaded, and probably computed on,
the later rows in memory. In that check no later value was shown, saved or used to
choose anything.

## Conventions

- A weight decided at close *t* is traded at close *t+1* and earns the return from
  *t+1* to *t+2*. Weights are 0 to 1, and cash earns zero.
- Cost is basis points times the absolute weight change, including the first
  purchase. It is charged to the return that follows the trade. There is no closing
  sale at the end.
- Weights between 0 and 1 drift as prices move, and the engine restores them daily for free.
  At 5 bps this omits an estimated 1.4 bps a year for the volatility rule and 1.8 for its
  constant (`results/facts.json`). No reported result includes it.
- The turn-of-the-month rule has to know the coming trading days. The exchange
  calendar is public in advance; here the dates in the file stand in for it, and
  weekdays do after its last row. The file's dates also reflect unscheduled closings,
  such as 29-30 October 2012, which nobody knew in advance. No later price is used.
- All series start on the same day, once 200 closes exist and the first decision
  has been traded.
- Annual figures use 252 days. Return is compound. Sharpe is the mean daily net
  return over its standard deviation, times the square root of 252, with no cash
  rate subtracted.
- Each rule is compared with a constant position equal to its own average exposure
  over the whole sample, which is known only in hindsight.
- Break-even cost is the cost, paid by both, at which the rule's annual return (or
  Sharpe) falls to that of its constant position. It is empty (`null`) if the rule is
  behind even at zero cost.

## Allowing for luck

The settings were fixed before the first run. All series in this section are net of 5 bps.

- **Bootstrap.** The Sharpe gap is the rule's annual Sharpe minus its constant's. It is
  measured again on 10,000 made-up histories of random 21-day blocks (circular: the end of the data
  runs on into its start; 5 and 63 days as sensitivities; fixed seed). A resample in which a
  series does not vary has no Sharpe ratio, so the code stops with an error. Rule and constant take the same days, and the
  constant's exposure stays at its hindsight value. This is a simple percentile version,
  not the studentized method of
  [Ledoit and Wolf (2008)](https://ideas.repec.org/a/eee/empfin/v15y2008i5p850-859.html).
- **Bonferroni.** Next to each 95% interval is one at 1 - 0.05/N, where N is the number of
  trial rows in the ledger.
- **Deflated Sharpe Ratio.** This uses active returns (rule minus constant), where zero is
  the right baseline; on raw returns the index's own rise would look like skill. It
  compares the daily Sharpe ratio with the one expected from the best of N trials without
  skill, given skewness and raw kurtosis. See
  [Bailey and Lopez de Prado (2014)](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf).
  It treats days and trials as independent. Its variance comes from only four trials, so
  it is very uncertain.
- **Undercount.** The ledger counts only runs made here, not the search by others behind
  these ideas, so both corrections are probably too small. An earlier version of one test also
  ran a 100-day trend window on the 1990-1991 excerpt. It checked only the ledger rows, and it
  is not in the ledger.

If the ledger ever holds a trial that `run.py` no longer runs, the Deflated Sharpe Ratio is
left empty (`null`), because that trial's Sharpe ratio is missing.

The two papers in this section and the source of the 200-day idea,
[Brock, Lakonishok and LeBaron (1992)](https://econpapers.repec.org/RePEc:bla:jfinan:v:47:y:1992:i:5:p:1731-64),
were seen only as search results.

## Files

- `lab/data.py`: pinned sources, sealed loader, comparison of the two files
- `lab/engine.py`: signals, delay, costs and measures
- `lab/inference.py`: block bootstrap and Deflated Sharpe Ratio
- `lab/ledger.py`, `results/ledger.csv`: one row per configuration run (cost levels are not
  separate configurations)
- `lab/report.py`, `results/numbers.tex`: every result number in the slides' text and
  tables; the chart reads `results/wealth.csv`
- `results/performance.csv`, `facts.json`, `wealth.csv`: the results themselves;
  `facts.json` holds the SHA-256 of `wealth.csv`, so the tests notice an edited curve
