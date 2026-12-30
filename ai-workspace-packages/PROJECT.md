Reader: a sceptical, quant-literate judge of the evidence. Success: reproducible Python, pytest, slides with script-written numbers, real data, sealed holdout, trial ledger.

Accepted in projects/equity-evidence-lab: (11) sealed loader, cost-aware engine, ledger, 200-day trend rule; (12) turn of the month and short-term reversal; (13) paired circular block bootstrap, Bonferroni intervals, Deflated Sharpe Ratio on active returns; (14) monthly volatility targeting, weight min(1, 10% / 21-day volatility), decided on a month's first trading day, plus an estimate of the omitted cost of restoring drifting weights (1.4 bps a year for the rule, 1.8 for its constant). 18 slides. Tests pass from the repository root; both reviewers accepted each idea (14 on its second attempt, after a false footnote was fixed).

Results 1990-10-17 to 2018-12-31, net of 5 bps. Volatility rule: Sharpe 0.65 against 0.52 for its constant exposure, gap 0.13 (95% -0.02 to 0.28), worst drawdown -32.2% against -45.5%; the gap comes almost wholly from lower volatility. Sharpe gaps of the others: trend 0.12, turn of the month -0.27, reversal -0.07; every interval includes zero. Deflated Sharpe at N=4: trend 0.35, turn of the month 0.33, reversal 0.73, volatility 0.31; none near 0.95. No edge shown, none ruled out. Ledger: 4 trials, 5 benchmarks.

Decisions: development ends 2018-12-31; holdout 2019-01-01 to 2022-12-28, S&P 500 only; NASDAQ (arch, to 2018) development-only. Decide at t, trade t+1, earn t+1 to t+2. Cash earns 0. Bootstrap settings and all rule settings fixed. Data from pinned PyPI packages because usual market data sites are not reachable. Papers for (14) were read as search extracts only.

Holdout events, disclosed: last close displayed once; later rows once loaded in memory during a test check. No choice used them.

Open, non-blocking: restore the caveat that the reversal's period pattern is no test of the 2019 paper; say in words that Cederburg et al. is weak support for volatility management; add a test for the rounding tolerance of the zero-variance check. The deck must stay at 18 slides or fewer.

Next action: an equal-risk combination of the four fixed rules, recorded as a trial, with correlations and diversification reported; then assess the path. A single final holdout run only once the book is fixed. Saved: factor ETF rotation.
