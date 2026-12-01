# P03 · Horner Witness

Category F, exploratory numerical analysis for scientific programmers and numerical methods instructors. Test whether one compensation pass recovers accuracy lost to cancellation in expanded polynomials. Deliver a reproducible Python CLI with condition-stratified CSV evidence, human-readable report and replay of one evaluation showing the local product and sum residuals.

## Locked experiment

Use expanded (x−1)^n for n in {4,7,10,13}. Test x = 1 ± m·2^(−k) for m in {17,23,29,31} and integer k from 8 to 22 inclusive. This gives 480 deterministic cases with dyadic inputs and exactly representable integer coefficients. Compute exact truth independently as (Fraction.from_float(x)−1)^n, and cross-check against exact rational Horner on every row. Compare ordinary binary64 Horner, one-pass compensated Horner (TwoProduct via Dekker split, Knuth TwoSum, and Horner recurrence on residuals), and high-precision Horner using Decimal with 160 decimal digits and exact float conversion. Publish ordinary and compensated sign failures, true relative errors, and the coefficientwise condition number κ=(|x|+1)^n/|x−1|^n. Primary denominator comprises all rows with 10^8 ≤ κ ≤ 10^24. Predict at least 80% of primary rows achieve both a 100-fold reduction in absolute error and compensated relative error below 10^-6. Give ties (including double-exact) zero credit for reduction. A pass needs at least 30 primary rows and zero high-precision reference discrepancies at binary64 rounding across the full grid. Reject the claim if any condition fails. Retain all severe-cancellation rows even when they give zero or wrong sign. Publish family-specific rates. No timing claims.

## Consulted comparators

- Graillat, Langlois and Louvet derive compensation by error-free transforms and explicitly relate the error to coefficient conditioning and final rounding. Use their correction recurrence and audit accuracy empirically in fixed condition bands. [Compensated Horner Scheme](https://graillat.perso.lip6.fr/papers/rr2005-04.pdf)
- NumPy documents ordinary descending-coefficient Horner and warns about accumulated rounding. The ordinary comparator mirrors these operations. Export coefficient order and per-input output for reproduction. [numpy.polyval](https://numpy.org/doc/stable/reference/generated/numpy.polyval.html)
- mpmath polyval is a configurable-precision polynomial evaluator. Use high-precision Horner as a comparator, with an independent exact factored oracle and a standard-library implementation for reproducibility. [mpmath polynomials](https://mpmath.org/doc/current/calculus/polynomials.html)
- Python documents exact construction of a rational from the binary float. Use this to avoid inadvertently comparing different inputs via rounded decimal string conversions. [fractions](https://docs.python.org/3/library/fractions.html)

## Challenges and controls

1. Near a multiple root relative error and conditioning both explode. Preserve absolute errors and sign errors, plot/report separate condition bands, include x=1 as an exact-root control outside relative-error counts, and keep exact dyadics instead of conflating input decimal conversion with evaluation loss.
2. A repeated-root family may produce atypically exact intermediary products. Challenge portability with an independent shifted repeated-root family (x−2)^n(x+3) with odd/even degrees, plus a well-conditioned positive-coefficient control. Show transfer results separately. Verify that product/sum residual pairs sum to the exact rational operation.

Independent fallback: reconstruct print-page order from folded signature imposition. A combinatorial CLI would model face flips and sheet folds and verify every page’s orientation and order for non-power-of-two booklets.
