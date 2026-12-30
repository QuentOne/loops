Reader: a sceptical, quant-literate judge of the evidence. Success: reproducible Python, pytest, slides with script-written numbers, real data, sealed holdout, trial ledger.

Accepted in projects/equity-evidence-lab: (11) sealed loader, cost-aware engine, ledger, 200-day trend rule; (12) turn of the month and short-term reversal; (13) circular block bootstrap, Bonferroni intervals, Deflated Sharpe Ratio on active returns; (14) monthly volatility targeting; (15) equal-weight combination of the four rules, with active-return correlations, active volatility, shares of gross active mean and netting. 18 slides. Tests pass from the repository root; both reviewers accepted each idea (15 on its first attempt).

Results 1990-10-17 to 2018-12-31, net of 5 bps. Combination: 5.4% a year against 4.5% for its constant exposure, Sharpe 0.66 against 0.52, gap 0.14 (95% -0.02 to 0.30), worst drawdown -23.8% against -34.1%, turnover 21.3 a year, cost 107 bps a year. Active volatility 4.3% against 8.1% for the average rule; netting saves 15 bps a year; reversal supplies 71% of the gross active mean. Its return lead ends at 9.0 bps of cost and its Sharpe lead at 10.7. Deflated Sharpe at N=5: combination 0.63, trend 0.32, turn of the month 0.30, reversal 0.70, volatility 0.28; none reaches 0.95. Every interval includes zero. No edge shown, none ruled out. Ledger: 5 trials, 6 benchmarks.

Decisions: development ends 2018-12-31; holdout 2019-01-01 to 2022-12-28, S&P 500 only; NASDAQ (arch, to 2018) development-only. Decide at t, trade t+1, earn t+1 to t+2. Cash earns 0. 5 bps is an assumption. All rule, weighting and bootstrap settings are fixed; the combination was fixed after the single results were known. Data from pinned PyPI packages because usual market data sites are not reachable.

Holdout events, disclosed: last close displayed once; later rows once loaded in memory during a test check. No choice used them.

Open, non-blocking: README should say the two weak rules trail 'on Sharpe', and give both break-even costs of the combination; slide 11 'Net means after 5 bps' is ambiguous; slides 3, 10, 11, 15, 16 are tight. All rules time one index: a strategy that does not depend on S&P 500 timing would add the most independent evidence.

Next action: assess the path. Saved: factor ETF rotation. A single final holdout run only once the whole book is fixed.
