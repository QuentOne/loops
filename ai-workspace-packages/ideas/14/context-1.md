Reader: a sceptical, quant-literate judge of the evidence. Success: reproducible Python, pytest, slides with script-written numbers, real data, sealed holdout, trial ledger.

Accepted in projects/equity-evidence-lab: (11) sealed loader, cost-aware engine, ledger, 200-day trend rule; (12) turn of the month and short-term reversal; (13) paired block bootstrap, Bonferroni intervals, Deflated Sharpe Ratio on active returns. 18 slides.

In progress (14): monthly volatility targeting, weight min(1, 10% / 21-day volatility), decided on the first trading day of a month. Attempt 1 passed all tests; one reviewer accepted all criteria, the other asked for one wording fix: the break-even slide footnote 'All net of 5 bps' is false, because break-even costs are found by varying the cost from zero. Restore the scope to correlations and t-statistics and test it. Small extras: ledger slide should say no other window was 'backtested'; README rule table should say 'decided', not 'reset', at the first close; bootstrap should reject NaN or infinite returns.

Attempt 1 results 1990-10-17 to 2018-12-31, net of 5 bps (not yet accepted): volatility rule Sharpe 0.65 against 0.52 for its constant, gap 0.13 (95% -0.02 to 0.28), worst drawdown -32.2% against -45.5%, Deflated Sharpe 0.31. Its gap comes almost wholly from lower volatility. Deflated Sharpe at N=4: trend 0.35, turn of the month 0.33, reversal 0.73; none near 0.95. No edge shown, none ruled out.

Decisions: development ends 2018-12-31; holdout 2019-01-01 to 2022-12-28, S&P 500 only; NASDAQ (arch, to 2018) development-only. Decide at t, trade t+1, earn t+1 to t+2. Cash earns 0. Bootstrap settings and all rule settings fixed. Data from pinned PyPI packages because usual market data sites are not reachable.

Holdout events, disclosed: last close displayed once; later rows once loaded in memory during a test check. No choice used them.

The deck must not grow beyond 18 slides.

Next action: fix the footnote and finish idea 14; then an equal-risk combination of the four rules, recorded as a trial; then assess the path. A single final holdout run only once the book is fixed. Saved: factor ETF rotation.
