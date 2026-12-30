Index timing book with a sealed holdout and trial ledger
Add one fixed volatility-targeting rule as the fourth trial
Need: the judge wants varied ideas honestly tested; volatility targeting is the last family before a combination.
Rule, fixed before any run, one variant: at the close of the first trading day of each month, weight = min(1, 10% / vol), vol = std of the last 21 daily returns x sqrt(252). Hold that weight until the next monthly decision takes effect. No leverage; cash earns 0. Usual one-day lag, start day, 5 bps, ledger, bootstrap, Bonferroni and Deflated Sharpe with N=4. Never tune target, window or timing.
The engine assumes weights are restored daily for free; fractional weights drift, so estimate that omitted cost for rule and constant.
Cite only these (read as search extracts, not full papers): Moreira, Muir 2017, Volatility-Managed Portfolios, J. Finance 72(4), doi.org/10.1111/jofi.12513 (monthly, inverse previous-month variance, US market from 1926). Harvey, Hoyle, Korgaonkar, Rattray, Sargaison, Van Hemert 2018, The Impact of Volatility Targeting, JPM 45(1), doi.org/10.3905/jpm.2018.45.1.014 (10% target, exponential volatility, data to 2017). Cederburg, O'Doherty, Wang, Yan 2020, On the performance of volatility-managed portfolios, JFE 138, doi.org/10.1016/j.jfineco.2020.04.015 (103 strategies, 53 higher Sharpe, 8 significant). Ours is a simplified long-only variant, not a replication; the papers' samples overlap ours.
Also fix: ledger slide discloses the 100-day test window on the 1990-1991 excerpt; 'last slide' on slide 16; say blocks are circular; zero-variance guard.
Risks: adding a trial changes N and every older corrected number and verbal claim; recheck all prose. Deck stays at 18 content slides or fewer: merge, not grow. Holdout stays closed. Report weak results plainly.
- One volatility rule: on each month's first trading day weight = min(1, 10%/annualised std of last 21 daily returns), held to the next decision; tests check a hand-worked weight, the cap and the monthly hold
- Tests show that changing later prices never changes earlier volatility-rule weights, and that the trade happens one close after the decision
- The ledger has exactly 4 trials, with one volatility row and its constant-exposure benchmark, no old row removed, and N=4 feeds Bonferroni and the Deflated Sharpe Ratio
- run.py regenerates all results, including the rule's return, Sharpe, drawdown, turnover, cost, Sharpe-gap intervals and Deflated Sharpe; the holdout is never loaded
- The estimated yearly cost of restoring drifting fractional weights is computed by script for the volatility rule and its constant, tested on a small example, and shown as omitted from results
- Slides and README define the rule, cite the three given papers, say it is a simplified variant whose choices were fixed before running, and state its result plainly, weak or not
- Every number and verbal claim in slides and README matches the regenerated results; the deck has no more slides than before (18)
- Ledger slide discloses the earlier 100-day test window, slides say the blocks are circular, the wrong 'last slide' reference is fixed, and the bootstrap handles zero variance with a tested clear error or result
Base: b763f8a5dfd14578bee0a68172c5188baa4b507d
