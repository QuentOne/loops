Foundations and a worked story: inferring the state of a reaction-diffusion equation
Matching minimax lower bound, so the contraction rates are optimal
Need: the essay proves how fast the posterior contracts but not whether anything can do better; the general theory judges rates by minimax lower bounds. Add a section after the contraction theorem: over any ball of H^alpha, alpha>0, no estimator recovers theta in L2 faster than N^{-alpha/(2alpha+2+d)}, nor the solution in L2(Q) faster than N^{-(alpha+1)/(2alpha+2+d)}, in probability. Proof is elementary: a hypercube of about J^d Fourier modes with frequency near J=N^{1/(2alpha+2+d)}; the upper stability bound keeps the Kullback-Leibler divergence of neighbours bounded; a coordinatewise two-point bound (Assouad's argument, proved in the text); projection onto the hypercube makes the loss bounded, which turns the bound in mean into one in probability; the lower stability bound handles prediction loss. Then state what follows with the contraction theorem for alpha>d: the rates are minimax over Sobolev balls, after checking uniformity of the upper bound over the ball. Say in words why both halves of the stability theorem are needed. Contrast with Kekkonen, whose abstract reports a minimax lower bound for the absorption term.
Also fix small leftovers: outlook wording, missing constants in the constants list, the sentence before the shift lemma, van der Vaart's name form.
New source: Tsybakov, Introduction to Nonparametric Estimation, 2009, link.springer.com/book/10.1007/b13794 (Chapter 2 treats minimax lower bounds).
Risks: comparing a bound in mean with one in probability; claiming optimality for alpha between 0 and d, where no upper bound is proved.
- The lower-bound theorem states the parameter class, range of alpha, both losses, the infimum over all estimators, and what the constants depend on
- The hypercube construction is proved to lie in the ball, with a correct count of modes for every N at least 1
- The divergence bound, two-point bound, reduction to the hypercube and passage from mean to probability are each proved correctly
- The prediction lower bound follows correctly from the lower half of the stability theorem
- The optimality conclusion is limited to alpha>d, compares like with like, and justifies uniformity of the contraction theorem over Sobolev balls
- Abstract, introduction, remarks and outlook agree with the new theorem and no longer say that no lower bound is shown
- The four small leftovers named in the plan are fixed
- New references are linked and claims about them match the plan; the paper compiles without undefined references or citations
Base: 7a5aa135748451e3ce3841e361b7903a30e2a09f
