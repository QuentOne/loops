Corrections companion: fix wrong and imprecise statements, with full proofs
Prove that Brownian paths are nowhere differentiable
Need: p.19 states that paths are nowhere alpha-Holder for alpha>1/2, in particular nowhere differentiable. The only argument, p.21, assumes |X_t-X_s|<=K|t-s|^alpha on an interval and contradicts the limit of quadratic sums. That excludes a uniform bound on an interval, not regularity at a single, possibly random, time. The statement is true; the student has no proof of it.
Design: append one entry, grade proof gap, in the existing format. Explain the gap with a deterministic function that is differentiable at one point but not alpha-Holder on any interval containing it, or an equally clear example. State and prove: for alpha in (1/2,1], a.s. there is no t>=0 with limsup_{h->0+} |X_{t+h}-X_t|/h^alpha finite. Take one coordinate, choose an integer m with m(alpha-1/2)>1, and work on t in [0,1). A bound with constant M near t forces m consecutive increments over grid intervals of length 1/n just after t to be at most 2M((m+2)/n)^alpha. By independence and the bounded normal density, the probability that this happens for some starting index is at most a constant times n^{1+m(1/2-alpha)}, which tends to 0. Take countable unions over M and unit time intervals. Deduce nowhere differentiability with alpha=1.
Also repair the interval argument: the quadratic sums converge in L2, so a.s. along a subsequence, and countably many rational intervals suffice.
Risks: off-by-one errors in the grid, increments reaching past time 1, measurability of the exceptional set (contain it in a null event), and treating a random t as fixed.
- The entry quotes the claim (p.19) and the argument (p.21) accurately, is graded as a proof gap, and says that the claim itself is true.
- It explains precisely why excluding a Holder bound on intervals does not exclude differentiability at a single time, with a correct example of a deterministic function.
- It states and proves that for each alpha in (1/2,1], a.s. no t>=0 has limsup as h decreases to 0 of |X_{t+h}-X_t|/h^alpha finite, for Brownian motion in R^d.
- The proof handles random t correctly, with correct grid indices, a stated choice of m, justified independence and small-ball bounds, and an exceptional set contained in a null event.
- It deduces explicitly that almost surely the path is differentiable at no t>=0.
- It repairs the p.21 interval argument: a.s. convergence along a subsequence is justified and all intervals are handled through countably many.
- The existing entries are unchanged in meaning, source.pdf is unchanged, and main.tex builds with the owner's test command without undefined references.
Base: 33bccfe5ae2144b86b2515005d25c436a7bcf79c
