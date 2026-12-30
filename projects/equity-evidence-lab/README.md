# Equity evidence lab

The data and backtest engine for a multi-strategy equity study, with four fixed rules
that split money between the S&P 500 and cash, and one equal-weight combination of
them. It makes **no claim of an edge**. The slides (`main.tex`) give the results, the
sources and their limits.

| Rule | Hold the index |
|---|---|
| 200-day trend | while it closes above its 200-day average |
| Turn of the month | for the returns of the last trading day of a month and the first three of the next |
| Short-term reversal | if 4r(t) + 3r(t-1) + 2r(t-2) + r(t-3) < 0 at close *t* |
| Volatility target | with weight min(1, 10% / volatility), decided at the close of each month's first trading day; volatility is the standard deviation of the last 21 daily returns times √252 |
| Combination | with the plain average of the four weights above, at each close |

Each rule has one variant, fixed before its first run. The combination was fixed before
its run, but after the results of the four rules were known, so it is not independent
confirmation. It keeps the two rules that trail their constants, is traded as one account
(opposite trades net before costs), and times the same single index as they do. No other
weighting, and no version without one of the rules, was run.

## Results

Each cell with a slash gives the rule, then a constant position of the same average exposure.
October 1990 to December 2018, net of 5 bps. The 5 bps is our assumption, not a sourced
figure.

| | Return a year | Sharpe | Worst drawdown | Turnover a year | Cost, bps a year | Sharpe gap, 95% interval | With Bonferroni | Deflated Sharpe |
|---|---|---|---|---|---|---|---|---|
| 200-day rule | 6.7% / 6.1% | 0.63 / 0.52 | -24.0% / -45.7% | 6.74 | 33.7 | -0.16 to 0.39 | -0.25 to 0.50 | 0.32 |
| Turn of the month | 1.6% / 1.7% | 0.25 / 0.52 | -21.7% / -13.4% | 24.01 | 120.0 | -0.64 to 0.09 | -0.76 to 0.19 | 0.30 |
| Reversal | 5.1% / 3.7% | 0.44 / 0.52 | -38.9% / -28.3% | 65.18 | 325.9 | -0.30 to 0.16 | -0.37 to 0.24 | 0.70 |
| Volatility target | 6.5% / 6.1% | 0.65 / 0.52 | -32.2% / -45.5% | 1.64 | 8.2 | -0.02 to 0.28 | -0.06 to 0.32 | 0.28 |
| Combination | 5.4% / 4.5% | 0.66 / 0.52 | -23.8% / -34.1% | 21.33 | 106.6 | -0.02 to 0.30 | -0.07 to 0.35 | 0.63 |

- **No clear edge.** Every interval for the Sharpe gap includes zero, and neither a rule nor the
  combination reaches 0.95 on the Deflated Sharpe Ratio. The intervals are wide, so this is
  not proof of no effect either.
- **Combining.** The rules' active returns (rule minus constant) have an average volatility of
  8.1% a year; the combination's is 4.3%. Netting saves 15 bps a year in costs. But 71% of its
  average active return before costs comes from the reversal.
- **The cost assumption matters.** The reversal leads its constant on Sharpe below about 3.5 bps
  and trails above. The combination's lead ends at about 10.7 bps.
- **Overlap.** The trend and volatility rules both hold about 75% on average, and their total
  returns correlate 0.78. Of the five periods on the slides, both beat their constants in the same two:
  the falls of 2000-02 and 2007-09.

**Zero cash and missing dividends.** A rule and its constant have the same average exposure.
Sharpe ratios measured over a steady cash rate would lower both mean returns by the same amount,
which costs the less volatile side more Sharpe. So zero cash flatters the trend rule,
the volatility target and the combination, which are less volatile than their constants, and works
against the turn of the month and the reversal, which are more volatile. Missing dividends push the
other way. The net effect was not measured.

## Published ideas behind the rules

We saw only abstracts and search extracts, not the full texts. Our versions are not replications.

- **Trend:** [Brock, Lakonishok and LeBaron (1992)](https://econpapers.repec.org/RePEc:bla:jfinan:v:47:y:1992:i:5:p:1731-64),
  data to 1986.
- **Turn of the month:** Lakonishok and Smidt (1988), data to 1986; McConnell and Xu (2008), data to 2005.
- **Reversal:** Baltussen, van Bekkum and Da (2019). Ours is long or flat, theirs long/short.
- **Volatility target**, a simplified long-only variant without leverage:
  [Moreira and Muir (2017)](https://doi.org/10.1111/jofi.12513);
  [Harvey, Hoyle, Korgaonkar, Rattray, Sargaison and Van Hemert (2018)](https://doi.org/10.3905/jpm.2018.45.1.014),
  data to 2017. [Cederburg, O'Doherty, Wang and Yan (2020)](https://doi.org/10.1016/j.jfineco.2020.04.015)
  is weak support: of 103 strategies, 53 had a higher Sharpe ratio when managed for volatility, 8
  significantly. We did not confirm its sample years.

McConnell and Xu, Baltussen and others, Moreira and Muir, and Harvey and others used years inside
this sample, so our tests are not independent of them.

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
  constant, and 1.3 for the combination and 2.3 for its constant (`results/facts.json`). No reported result includes it.
- The turn-of-the-month rule has to know the coming trading days. The exchange
  calendar is public in advance; here the dates in the file stand in for it, and
  weekdays do after its last row. The file's dates also reflect unscheduled closings,
  such as 29-30 October 2012, which nobody knew in advance. No later price is used.
- All series start on the same day, once 200 closes exist and the first decision
  has been traded.
- Annual figures use 252 days. Return is compound. Sharpe is the mean daily net
  return over its standard deviation, times the square root of 252, with no cash
  rate subtracted.
- Each rule, and the combination, is compared with a constant position equal to its own average exposure
  over the whole sample, which is known only in hindsight.
- Break-even cost is the cost, paid by both, at which the rule's annual return (or
  Sharpe) falls to that of its constant position. It is empty (`null`) if the rule is
  behind even at zero cost.

## Allowing for luck

These settings were fixed before the first run. All series in this section are net of 5 bps.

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
  It treats days and trials as independent, though the combination is the average of the other
  four trials. Its variance comes from only five trials, so it is very uncertain.
- **Undercount.** The ledger counts only runs made here, not the search by others behind
  these ideas, so both corrections are probably too small. An earlier version of one test also
  ran a 100-day trend window on the 1990-1991 excerpt. It checked only the ledger rows, and it
  is not in the ledger.

If the ledger ever holds a trial that `run.py` no longer runs, the Deflated Sharpe Ratio is
left empty (`null`), because that trial's Sharpe ratio is missing.

The two papers in this section were seen only as search results.

## Files

- `lab/data.py`: pinned sources, sealed loader, comparison of the two files
- `lab/engine.py`: signals, their average, delay, costs and measures
- `lab/inference.py`: block bootstrap and Deflated Sharpe Ratio
- `lab/ledger.py`, `results/ledger.csv`: one row per configuration run (cost levels are not
  separate configurations)
- `lab/report.py`, `results/numbers.tex`: every result number in the slides' text and
  tables; the chart reads `results/wealth.csv`
- `results/performance.csv`, `facts.json`, `wealth.csv`: the results themselves;
  `facts.json` holds the SHA-256 of `wealth.csv`, so the tests notice an edited curve
