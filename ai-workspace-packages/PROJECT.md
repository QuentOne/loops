Reader: a sceptical, quant-literate judge of the evidence. Success: reproducible Python, pytest, slides with script-written numbers, real data, sealed holdout, trial ledger.

Accepted in projects/equity-evidence-lab: (11) sealed loader, cost-aware engine, ledger, 200-day trend rule; (12) turn of the month and short-term reversal; (13) paired block bootstrap, Bonferroni intervals, Deflated Sharpe Ratio on active returns, period results for all rules. 18 slides. Tests pass from the repository root; both reviewers accepted each idea.

Results 1990-10-17 to 2018-12-31, net of 5 bps, Sharpe of rule minus its constant exposure, 95% interval (21-day blocks): trend 0.12 (-0.16 to 0.39), turn of the month -0.27 (-0.64 to 0.09), reversal -0.07 (-0.30 to 0.16). Deflated Sharpe 0.36, 0.35, 0.74; none near 0.95. All three trailed their constants on return March 2009 to December 2018. No edge shown, none ruled out. Ledger: 3 trials, 4 benchmarks; N feeds the corrections automatically.

Decisions: development ends 2018-12-31; holdout 2019-01-01 to 2022-12-28, S&P 500 only; NASDAQ (arch, to 2018) development-only. Decide at t, trade t+1, earn t+1 to t+2. Cash earns 0. Bootstrap settings fixed. Data from pinned PyPI packages because usual market data sites are not reachable.

Holdout events, disclosed: last close displayed once; later rows once loaded in memory during a test check. No choice used them.

Open, non-blocking: 'no other window was run' is not strictly true, since an earlier test ran a 100-day window on the 1990-1991 excerpt, checking only ledger rows: disclose it on the ledger slide and fix the test comment; slide 16 'last slide' should be 'previous slide'; slide 10 should say blocks are circular; guard the bootstrap against zero variance. The deck is long: shorten rather than grow.

Next action: volatility targeting (one variant) and an equal-risk combination of the rules, both recorded as trials, then assess the path. A single final holdout run only once the book is fixed. Saved: factor ETF rotation.
