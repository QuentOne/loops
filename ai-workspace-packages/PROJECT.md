Reader: a sceptical, quant-literate judge of the evidence. Success: reproducible Python, pytest, slides with script-written numbers, real data, sealed holdout, trial ledger.

Accepted in projects/equity-evidence-lab: (11) sealed loader, cost-aware engine, ledger, 200-day trend rule; (12) turn of the month and short-term reversal, one variant each, fixed before the run. 11 slides. Tests pass from the repository root; both reviewers accepted both ideas.

Results 1990-10-17 to 2018-12-31, net of 5 bps, Sharpe of rule against constant exposure at its own average: trend 0.63 v 0.52 (t 0.7), turn of the month 0.25 v 0.52 (t -1.3), reversal 0.44 v 0.52 (t -0.6). Turnover a year 6.7, 24, 65. Break-even cost on return 13.1, 4.6, 7.1 bps; on Sharpe 24.4, none, 3.5. Daily correlations 0.27 to 0.42. No edge shown. Ledger: 3 trials, 4 benchmarks.

Decisions: development ends 2018-12-31; holdout 2019-01-01 to 2022-12-28, S&P 500 only; NASDAQ (arch, to 2018) development-only. Decide at t, trade t+1, earn t+1 to t+2. Cash earns 0. Data from pinned PyPI packages because usual market data sites are not reachable.

Holdout events, disclosed: last close displayed once; later rows once loaded in memory during a test check. No choice used them.

Open, non-blocking: file dates also contain unscheduled closings (29-30 Oct 2012), add a caveat; slide 9 'ahead of it' should name the constant position; typed-number check misses cost levels and years; the WINDOW=100 test should use made-up prices so that 'no other window was run' is literally true; the 4-3-2-1 weights may be the 2019 paper's own, so soften 'our choice'; a comment in test_break_even_cost_by_hand miscounts the trades.

Next action: volatility targeting (one variant), equal-risk combination of all rules, block-bootstrap intervals and the deflated Sharpe over all trials; one or two ideas. Only then consider one final holdout run. Saved: factor ETF rotation.
