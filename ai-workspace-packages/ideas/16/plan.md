Index timing book with a sealed holdout and trial ledger
Test every result against a real cash rate instead of zero
Need: the deck admits that zero cash flatters rules less volatile than their constants (trend, volatility target, combination: the three shown as ahead) but says the effect is not measured. A judge will ask for the number.
Evidence: the already pinned package arch 9.0.0 holds arch/data/frenchdata/frenchdata.csv.gz (SHA-256 f23436727b01d879e1372e3ee277514b0962a23d2b158f1aee6a402a90994f52), monthly percent columns Mkt-RF, SMB, HML, RF, 1926-07 to 2018-11, from Ken French's library as its docstring states. Only RF is needed. It ends before the holdout.
Design: spread each month's RF evenly by compounding over that month's trading days in the price file. Excess daily return = weight x (index return - cash rate) - cost, which equals earning cash on the uninvested part and then subtracting cash. Recompute Sharpe, gap, 95% and Bonferroni intervals and Deflated Sharpe for all four rules and the combination against their constants, next to zero-cash figures on the same days to 2018-11-30. This is a sensitivity of configurations already in the ledger: same weights, no new trial, N stays 5, headline results stay as they are.
Dividends stay missing, so also give the steady dividend yield that would bring each gap back to its zero-cash value; this is arithmetic, not data.
Also fix open wording: README 'trail on Sharpe', both break-even costs of the combination; slide 11 'Net means'.
Risks: percent units, month matching, partial months, look-ahead (weights do not use RF), crowded slides, stale 'not measured' prose. Holdout stays closed. Report whichever way it moves.
- The RF column is read from the pinned arch file after a SHA-256 check, never past 2018-12-31; source, column, dates and limits are stated in README and the data slide
- Tests on a small sample check by hand the percent-to-daily conversion within a month and the excess return formula with cost, and show it equals cash on the uninvested part minus the cash rate
- run.py computes for all four rules and the combination, against their constants, zero-cash and cash-rate Sharpe gaps on identical days to 2018-11-30, with 95% and Bonferroni intervals and Deflated Sharpe
- Weights, headline results and all ledger rows are unchanged, N stays 5, and the text says why this is a sensitivity and not a new trial
- The steady dividend yield that would return each gap to its zero-cash value is computed by script, tested by substituting it back, and labelled as arithmetic, not measured dividends
- A slide shows the comparison for all rules and says plainly which leads shrink or grow and whether any conclusion changes; the old 'not measured' statement is updated everywhere it is no longer true
- README says the two weak rules trail on Sharpe and gives both break-even costs of the combination; the slide note 'Net means after 5 bps' is made unambiguous
- Every number and verbal claim in slides and README matches the regenerated results; the deck has at most 18 slides with no overflowing or crowded-out content
Base: e72f1f6aea052c638ca5df1a7691ce5b950d1cfa
