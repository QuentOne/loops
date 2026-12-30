Reader: a sceptical, quant-literate judge of the evidence. Success: reproducible Python, pytest, slides with script-written numbers, real data, sealed holdout, trial ledger.

Accepted in projects/equity-evidence-lab: (11) sealed loader, cost-aware engine, ledger, 200-day trend rule; (12) turn of the month and short-term reversal; (13) circular block bootstrap, Bonferroni intervals, Deflated Sharpe Ratio on active returns; (14) monthly volatility targeting; (15) equal-weight combination of the four rules with a diversification study; (16) every result repeated over a real monthly cash rate. 18 slides, the agreed maximum. Tests pass from the repository root; both reviewers accepted each idea.

Results 1990-10-17 to 2018-12-31, net of 5 bps, zero cash. Combination: 5.4% a year against 4.5% for its constant exposure, Sharpe 0.66 against 0.52, gap 0.14 (95% -0.02 to 0.30), worst drawdown -23.8% against -34.1%; its lead ends at 9.0 bps of cost on return and 10.7 on Sharpe. Deflated Sharpe at N=5: combination 0.63, trend 0.32, turn of the month 0.30, reversal 0.70, volatility 0.28; none reaches 0.95. Every interval includes zero.
Over the cash rate, to 2018-11-30, Sharpe gaps move from 0.10 to 0.07 (trend), -0.28 to -0.20 (turn of the month), -0.08 to -0.02 (reversal), 0.13 to 0.09 (volatility), 0.14 to 0.12 (combination); no conclusion changes. No edge shown, none ruled out. Ledger: 5 trials, 6 benchmarks.

Decisions: development ends 2018-12-31; holdout 2019-01-01 to 2022-12-28, S&P 500 only; NASDAQ (arch, to 2018) development-only. Decide at t, trade t+1, earn t+1 to t+2. 5 bps is an assumption. All rule, weighting and bootstrap settings are fixed. Data from pinned PyPI packages; the cash rate is column RF of arch 9.0.0 frenchdata (monthly, 1926-07 to 2018-11), whose instrument the package does not name. The same file has monthly market, SMB and HML factors including the market's dividends.

Holdout events, disclosed: last close displayed once; later rows once loaded in memory during a test check. No choice used them.

Open, non-blocking: say on the cash slide that the volatility target's mean return is slightly below its constant's on those days; the reversal's 3.5 bps break-even is for zero cash; table rules touch some slide titles.

Next action: assess the path; its measure is met. All rules time one index, so the most useful next work is a strategy that does not depend on S&P 500 timing. Saved: factor ETF rotation. A single final holdout run only once the whole book is fixed.
