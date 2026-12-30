Corrections companion: fix wrong and imprecise statements, with full proofs
Start the corrections companion with three false statements
Need: a student revising from source.pdf can memorise false claims. Evidence, read on the pages: p.9 Ex 2.10 says ES_n=0 for all n though X_1=-1 a.s.; p.12 Kelly box says betting more than Kelly eventually ruins the gambler; p.26 Intuition says that when K has infinite mass near 0 only the compensated sum converges and the absolute sum diverges.
Design: new root main.tex, plain article class with common AMS packages, readable alone. A short note says what it is, that source.pdf is unchanged, how entries are graded (false, proof gap, missing hypothesis, presentation) and that the course notes were not available. Each entry has the same parts: source page and exact quote, what fails, corrected statement, proof, what survives.
Entry 1: ES_n=-1 for n>=1; still a martingale for n>=1, not from S_0=0; a.s. limits survive; ES_n^- = ES_n^+ + 1, both tend to infinity.
Entry 2: for 1/2<p<1 and constant fraction f in [0,1), growth rate g(f)=p log(1+f)+q log(1-f) has a unique zero f_c in (p-q,1); wealth tends to infinity below f_c and to 0 above it; treat f=f_c honestly.
Entry 3: for a Levy measure K the jumps of size at most 1 up to time t>0 are absolutely summable a.s. iff the integral of |y| over 0<|y|<=1 is finite, and otherwise the sum is infinite a.s.; Gamma counterexample K(dy)=e^{-y}/y dy on y>0.
Risks: a wrong correction is worse than the original, so every step is justified and named theorems have their hypotheses checked. Compiling proves nothing about the mathematics; review must re-derive it. Must build with both latexmk and tectonic.
- Root main.tex builds with the owner's test command into a non-empty main.pdf with no undefined references, and source.pdf is unchanged.
- An opening note states the purpose, the grades used, that source.pdf is unchanged, and that the course notes and example sheets were not available for checking.
- Each of the three entries gives its source.pdf page, an accurate quotation of the disputed text, a grade, what fails, a corrected statement, a proof, and what survives of the original.
- The Ex 2.10 entry (p.9) proves that ES_n=-1 for all n>=1, that (S_n), n>=1, is a martingale, that S_n/n tends to 1 a.s., and that ES_n^- = ES_n^+ + 1 tends to infinity.
- The Kelly entry (p.12) proves for 1/2<p<1 that the growth rate has a unique zero f_c in (p-q,1), that wealth tends a.s. to infinity for 0<f<f_c and to 0 for f_c<f<1, and says correctly what is or is not claimed at f=f_c.
- The Kelly entry gives a numerical example of a fraction above Kelly with positive growth, with correct arithmetic.
- The jump entry (p.26) proves that small jumps up to a fixed time are absolutely summable a.s. if and only if the integral of |y|K(dy) over 0<|y|<=1 is finite, and that otherwise their sum is infinite a.s.
- The jump entry verifies that K(dy)=e^{-y}/y dy on y>0 has infinite mass near 0 yet absolutely summable jumps, contradicting the quoted sentence.
Base: bc4a24906d72648250cb61400cf0e4bc31097c84
