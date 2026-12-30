Reader: a sceptical, quant-literate judge of the evidence. Success: reproducible Python, pytest, slides with script-written numbers, real data, sealed holdout, trial ledger.

State: first change built in projects/equity-evidence-lab, not yet accepted. It has a sealed loader, a cost-aware engine, a ledger, one 200-day trend rule, and slides. The controller's test failed on attempt 1 because the test command runs from the repository root, not the project folder: imports of lab and run failed. The same tests passed when started inside the project folder. No review has happened.

Decisions: development ends 2018-12-31, holdout 2019-01-01 to 2022-12-28. Decide at close t, trade at close t+1. Base cost 5 bps. Cash earns 0. Data only from pinned PyPI packages (skfolio, arch), checked by SHA-256, because usual market data sites are not reachable where this runs. The 200-day rule was fixed in advance and not tuned.

Holdout events disclosed in slides and README: the last close was displayed once while checking file dates, and later rows were once loaded in memory while the date filter was disabled for a test check. No choice used them.

Builder-reported, unreviewed: net Sharpe 0.63 for the rule against 0.52 for constant exposure, with no significant difference.

Next action: make the tests pass from the repository root and include the slide build in the tests, then review. Later: reversal, turn of the month, volatility targeting, deflated Sharpe, combination. Saved: factor ETF rotation.
