# Independent method and implementation review

Reviewer `/root/methods`, 2026-12-01. Frozen V1 `321021b52156c79e8bd92de99945d899042fdfae`. Owner `/root/p03`. I read CONTRACT.md, the Fourier and threshold implementation, smooth and DC controls, quadrature witness and all measured tables in an archive of this revision. I had no author role.

**Verdict — H1, H2 and H3 are supported for the declared grid experiment.** The hard sum and the average have identical input coefficients and harmonic cutoffs. The Fejér gain is exactly (K+1−k)/(K+1). Both edges of the unit interval contribute to the excursion metric. The 10–90% width uses upward crossings within the plateau-center interval; the scope is a chosen definition of leading-edge width.

**Checks run:**

```sh
python3 margin.py experiment /tmp/b19e-method/gibbs-rerun
for t in /tmp/b19e-method/gibbs-rerun/*; do cmp "$t" "evidence/$(basename "$t")" || exit 1; done
python3 -B /tmp/b19e-method/P03.py
python3 margin.py compare --duty 1/3 --budget 31 --points 64
python3 margin.py compare --duty 1/3 --budget 31 --points 16384
```

The CLI reported true for all four checks. Four CSV files and the JSON verdict matched byte for byte. I independently evaluated coefficients as (1−exp(−2πikd))/(2πik), sampled both spectra with a real inverse FFT and compared all 48 min/max pairs. Largest difference was 9.99e−16. Independently bracketing each crossing, then solving the trigonometric polynomial with Brent's method, reproduced all ten null widths; the largest difference from sampled and interpolated widths was 1.056e−6 turns over the two registered grids. Direct adaptive integration of the positive kernel for d=1/32, K=31 gave 0.77385781237 at the pulse center. All narrow conditions are retained. No random-sample inference is needed here.

**M1 · custom grid resolution · minor on V1.** `compare` admits the sampling-theorem minimum of 2K+2 points. At d=1/3, K=31, the 64-point and 16,384-point hard-cutoff widths were 0.02121594 and 0.01415336 turns. A 49.9% difference is possible even when the harmonic budget is representable. For the Fejér result the widths were 0.03775691 and 0.03348267 turns. In custom comparisons the chosen grid controls the reported interpolation accuracy. Owner `/root/p03` should distinguish this minimum from a practical width-resolution recommendation or supply a refinement diagnostic. A small documented example suffices. The registered 8192/16384 grids meet their much finer observed agreement.

The square-wave stationary phases lie exactly on both dyadic grids. Their equality on those grids checks the coefficients and the analytic witness. It gives limited evidence about sampling arbitrary off-grid extrema. The 1/3-duty and narrow test cases and the independent root calculation address different pieces of that concern.
