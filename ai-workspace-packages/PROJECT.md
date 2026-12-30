Reader: a sceptical, quant-literate judge of the evidence. Success: reproducible Python, pytest, slides with script-written numbers, real data, sealed holdout, trial ledger.

Accepted: idea 11, the foundation in projects/equity-evidence-lab. lab/data.py (pinned PyPI sources, SHA-256, loader that drops rows after 2018-12-31), lab/engine.py (decide at close t, trade at t+1, earn t+1 to t+2, costs per weight change), lab/ledger.py, lab/report.py, run.py (rebuilds results/), main.tex (8 slides). Tests pass from the repository root, slide build included. Both reviewers accepted; the checker reproduced results byte for byte and with separate code.

Result 1990-10-17 to 2018-12-31 at 5 bps: 200-day rule 6.7% a year, volatility 11.3%, Sharpe 0.63, drawdown -24.0%; buy and hold 7.8%, 17.6%, 0.52, -56.8%; constant 75% exposure 6.1%, 13.2%, 0.52, -45.7%. Sharpe gap t is about 0.7: no edge shown. At 20 bps the rule earns less than constant exposure. Ledger: 1 trial, 2 benchmarks.

Decisions: holdout 2019-01-01 to 2022-12-28, S&P 500 only; NASDAQ (arch, to 2018) is development-only. Cash earns 0. Usual market data sites are not reachable, so data comes from PyPI packages. skfolio calls its data stale and for testing only.

Holdout events, disclosed: last close displayed once while checking dates; later rows once loaded in memory with the filter disabled during a test check. No choice used them.

Open, non-blocking: use extreme factors (1e6, 1e-6) in the no-look-ahead test; slide 3 should say the largest gap was first reached on 5 Dec 2014; check every wealth.csv month without the data; catch typed whole numbers in slides.

Next action: fix these with the next idea, then add fixed-in-advance reversal and turn-of-the-month rules, each judged against its own constant-exposure match; then volatility targeting, deflated Sharpe with block bootstrap, and a combination. Saved: factor ETF rotation.
