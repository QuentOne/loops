Reader: a sceptical, quant-literate judge of the evidence. Success: reproducible Python, pytest, slides with script-written numbers, real data, sealed holdout, trial ledger.

State: first change built in projects/equity-evidence-lab, not yet accepted. It has a sealed loader, a cost-aware engine, a ledger, one 200-day trend rule and slides. Attempt 2 passed the owner's test from the repository root, including the slide build. Reviewer accepted; checker asked for changes. All 8 criteria were judged met by both. One blocking finding: the slide 6 title says the rule gained in two bear markets and lagged the rest of the time, which the monthly results contradict.

Decisions: development ends 2018-12-31, holdout 2019-01-01 to 2022-12-28. Decide at close t, trade at close t+1. Base cost 5 bps. Cash earns 0. Data only from pinned PyPI packages (skfolio, arch), checked by SHA-256, because usual market data sites are not reachable where this runs. The 200-day rule was fixed in advance and not tuned.

Holdout events disclosed in slides and README: the last close was displayed once while checking file dates, and later rows were once loaded in memory while the date filter was disabled for a test check. No choice used them.

Results 1990-10 to 2018-12 at 5 bps: net Sharpe 0.63 for the rule against 0.52 for constant exposure; the gap is not statistically significant.

Next action: correct the slide 6 title and its test, name the data origin from the package documentation, test that a tampered file is refused, and record the start day in benchmark ledger rows. Then review again. Later: reversal, turn of the month, volatility targeting, deflated Sharpe, combination. Saved: factor ETF rotation.
