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
confirmation. It keeps the two rules that trail their constants on Sharpe, is traded as one account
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
  and trails above. The combination's lead over its constant ends at about 9.0 bps on return and
  about 10.7 bps on Sharpe.
- **Overlap.** The trend and volatility rules both hold about 75% on average, and their total
  returns correlate 0.78. Of the five periods on the slides, both beat their constants in the same two:
  the falls of 2000-02 and 2007-09.

### Over a cash rate instead of zero

The results above let cash earn zero. A rule and its constant have the same average exposure, so a
steady cash rate lowers both mean returns by the same amount, which costs the less volatile side
more Sharpe. So zero cash flatters the trend rule, the volatility target and the combination,
which are less volatile than their constants, and works against the turn of the month and the
reversal, which are more volatile. This table measures it with a real cash rate (see Data).

Each cell with an arrow gives zero cash, then the cash rate, net of 5 bps on the same 7,087 days,
17 October 1990 to 30 November 2018. The rate file ends one month before the headline sample, so
the zero-cash figures differ a little from those above. The intervals and the Deflated Sharpe are
over the cash rate; `results/facts.json` (`cash`) has both versions.

| | Sharpe, rule | Sharpe, constant | Sharpe gap | 95% interval | With Bonferroni | Deflated Sharpe | Restoring yield |
|---|---|---|---|---|---|---|---|
| 200-day rule | 0.63 → 0.46 | 0.54 → 0.39 | 0.10 → 0.07 | -0.21 to 0.35 | -0.29 to 0.45 | 0.26 | 2.9% |
| Turn of the month | 0.25 → 0.19 | 0.54 → 0.39 | -0.28 → -0.20 | -0.56 to 0.16 | -0.69 to 0.26 | 0.29 | 2.6% |
| Reversal | 0.46 → 0.37 | 0.54 → 0.39 | -0.08 → -0.02 | -0.26 to 0.21 | -0.33 to 0.29 | 0.69 | 2.5% |
| Volatility target | 0.66 → 0.48 | 0.54 → 0.39 | 0.13 → 0.09 | -0.05 to 0.24 | -0.10 to 0.28 | 0.25 | 2.7% |
| Combination | 0.67 → 0.51 | 0.54 → 0.39 | 0.14 → 0.12 | -0.04 to 0.28 | -0.09 to 0.33 | 0.57 | 2.9% |

- **What moves.** The leads of the 200-day rule, the volatility target and the combination shrink. So do
  the deficits of the turn of the month and the reversal.
- **No conclusion changes.** The same three lead, all intervals in both versions include zero, and no
  Deflated Sharpe Ratio reaches 0.95.
- **The volatility target's lead comes only from lower volatility.** On these days its average daily net return
  is slightly below its constant's, with zero cash and over the cash rate.
- **Missing dividends push the other way.** We have no dividend data, so their effect is not measured.
  The restoring yield is arithmetic, not measured dividends: the steady yearly dividend yield on the
  index, a 252nd part each day, that would bring each gap over the cash rate back to its zero-cash value.
- **A sensitivity, not a new trial.** The weights, exposures and costs are exactly those already in the
  ledger. Only the return subtracted changes, and nothing was chosen from the outcome. So the
  ledger gets no row, N stays 5, and the headline results stay as they are.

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

| | Main series | Cross-check | Cash rate |
|---|---|---|---|
| PyPI package | skfolio 1.18.8 | arch 9.0.0 | arch 9.0.0 |
| File | `skfolio/datasets/data/sp500_index.csv.gz` | `arch/data/sp500/sp500.csv.gz` | `arch/data/frenchdata/frenchdata.csv.gz` |
| Dates in file | 1990-01-02 to 2022-12-28 | 1999-01-04 to 2018-12-31 | 1926-07 to 2018-11, monthly |
| Dates used | to 2018-12-31 | all | 1990-10 to 2018-11 |
| Column | `SP500` (close) | `Close` | `RF`, percent a month |
| SHA-256 | `894c34431c284f86aa64a467e176e2a3c9b697c857eb9ab35006c2dd55d3fdf2` | `1e028cbb9c400cc018c816ccc439b33c919387e726c3ed5ca2c05c82746059de` | `f23436727b01d879e1372e3ee277514b0962a23d2b158f1aee6a402a90994f52` |
| Package's description | "daily adjusted closing prices" | "OHLC, adjusted close and the trading volume" | "the risk-free rate" |
| Original source | Not named by the package | Not named by the package | "Provided by Ken French", with a link to his data library |
| Limits | Price only, no dividends; an index, not tradable; the package's own caution below | Price only, no dividends; an index, not tradable; no check on 1990-1998; may share the main series' origin | Rounded to 0.01% a month; the package does not say which instrument it is; no second file to check it |

**The main file is example data, not an authority.** skfolio's docstring says it is
"provided solely for testing and example purposes. It is a stale dataset and does not
reflect current or accurate market prices", and that it "should not be relied upon as
authoritative market data". What supports it here is the second file: over 1999-2018
both have the same 5,031 days and no close differs by more than 0.00012 index points
(`results/facts.json`). In arch, `Close` and `Adj Close` are equal on every row, so
"adjusted" makes no difference in those years. Nothing here checks 1990-1998.

The downloaded files are not committed. `tests/data/sp500_1990_1991.csv` and
`tests/data/rf_1990_1991.csv` are short excerpts of the main series and the cash rate for the tests.

**Holdout.** Development ends on 2018-12-31. The loader skips later rows by date,
before reading their values, and has no option to include them. The seal is a
procedure, not a blind test: 2019-2022 is known history, and the holdout's last
close (2022-12-28) was displayed once while checking file dates, before any rule
was fixed. After the 200-day rule was fixed, the loader's date filter was briefly
disabled during a check of the tests, and a test loaded, and probably computed on,
the later rows in memory. In that check no later value was shown, saved or used to
choose anything.

## Conventions

- A weight decided at close *t* is traded at close *t+1* and earns the return from
  *t+1* to *t+2*. Weights are 0 to 1, and cash earns zero except in the cash-rate table.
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
  rate subtracted except in the cash-rate table.
- **Cash rate.** Each month's rate is spread evenly, by compounding, over all of that month's trading days
  in the price file. The daily return over cash is weight x (index return - cash rate) - cost. That is
  the same as earning the rate on the uninvested part and then subtracting it from the whole account.
  The weights never use the rate.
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
- `lab/engine.py`: signals, their average, delay, costs, cash rate and measures
- `lab/inference.py`: block bootstrap and Deflated Sharpe Ratio
- `lab/ledger.py`, `results/ledger.csv`: one row per configuration run (cost levels and
  the cash rate are not separate configurations)
- `lab/report.py`, `results/numbers.tex`: every result number in the slides' text and
  tables; the chart reads `results/wealth.csv`
- `results/performance.csv`, `facts.json`, `wealth.csv`: the results themselves;
  `facts.json` holds the SHA-256 of `wealth.csv`, so the tests notice an edited curve
