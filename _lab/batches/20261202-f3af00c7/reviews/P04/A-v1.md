# P04 independent evidence review · V1

2026-12-02 UTC · Reviewer A `/root/review_a` · independent review of problem, hypotheses, prior work and scope. Snapshot `7695ce8a74004e1910cb1d84980c95a15f490c79`. Files were read by listing the commit's project subtree and extracting each blob by object ID with `git cat-file blob`. Tests and new outputs ran in /tmp. This is a V1 review.

## Verdict

Pass for the specified single-reflection geometric flux and known Gaussian width. The numerical threshold, oracle, and phase and grid checks reproduce. Knowledge of the instrument width makes the very small ratio possible. A direct sensitivity analysis is inexpensive and sharply illustrates the inference boundary.

## Evidence

Reviewed PROTOCOL.md, committed before V0 in d34adffb, both paths from ray coordinates to angular pixels, the inversion, and the fixed 16 cells with equal weighting. `python -B bowedge.py sweep --out /tmp/f3-a-bow-v1` reproduced the conditions.csv byte-for-byte. Median baseline and corrected absolute errors were 0.001432938663880834 and 0.0000114192360894938, ratio 0.00796910319843491. Maximum oracle discrepancy was 0.00002229320611490948 degrees. Reopening every compressed profile via gzip and csv and summing flux times 0.025 degrees returned 1.0000000000 in all sixteen at ten displayed places. A three-sample parabolic reconstruction returned for example 47.09189 degrees at n=1.30, sigma=0.05 and 32.64568 at n=1.40, sigma=0.8.

Stull equation 22.13 agrees with the simulation's angular convention. The Wang/van de Hulst paper treats wavelength-dependent Airy/Mie peak positions, while the modern partial-rainbow inversion analyzes actual noisy/incomplete signals and estimates size as well as index. Both highlight why this experiment's conclusion is restricted to its forward model and angular observable. The reported density is per degree with constant path throughput. [Stull](https://www.eoas.ubc.ca/books/Practical_Meteorology/prmet/Ch22-Optics.pdf) · [Wang and van de Hulst](https://pubmed.ncbi.nlm.nih.gov/20581954/) · [Partial rainbow refractometry](https://www.frontiersin.org/journals/physics/articles/10.3389/fphy.2023.1326332/full)

## Independent derivation and sensitivity

The ideal fold-Gaussian intensity is proportional to exp(−z²/4) D_{−1/2}(−z), whose derivative has the sign of D_{1/2}(−z). `brentq(lambda z: scipy.special.pbdv(.5,-z)[0], .1, 1.5)` gives 0.7649508673897595, independently verifying the correction coefficient. I read only the observed angles and n,σ columns from the raw 16-cell table, inverted the stationary angle formula by scalar bisection/Brent rooting, and multiplied the applied correction by 0.5, 0.9, 1, 1.1 and 1.5. Corrected-to-baseline median error ratios were respectively 0.499367, 0.099758, 0.007969, 0.099748 and 0.498166. Report an explicitly exploratory width-calibration analysis with generating and assumed σ named separately. A ten percent error already costs more than an order of magnitude relative to the nominal residual, while the half-error criterion survives this ten percent perturbation. This experiment provides no physical-droplet validation, as the project acknowledges.
