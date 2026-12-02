# Hidden Peak Quadrature

**A 33-point scouting grid reduced false convergence from 98.05% to 85.45% in 2,000 narrow triangular-pulse trials. The preregistered goal was a 50% relative reduction. The observed reduction was 12.85%.** This reproducible numerical experiment measures what an integrator can infer when a function evaluation is its only source of information. Every pulse location, budget, estimate, stopping decision and analytic integral is archived.

![Exact missed pulse, scouting sensitivity, and accuracy at equal function-call cost](evidence/atlas.png)

## Replay the missed peak

Run these commands from this directory with Python 3.10 or later. Numerical experiments, analysis and tests use only the standard library. Tested with CPython 3.12.14.

```sh
python pilot.py
python experiment.py trace stress-128-6 scout32 --cap 129
python experiment.py trace stress-128-6 force-scout32 --cap 129
```

The JSON trace lists every distinct query in evaluation order. Here the hidden pulse is centered at 1/64, with full support width 1/128. The early-stopped scout spends 33 calls, returns zero and reports zero estimated error. With the same initial grid, forcing all 129 calls gives an estimate of 1. The exact integral is 1. The [preregistered protocol](PROTOCOL.md) defines the sample, thresholds and comparisons. The [iteration record](ITERATIONS.md) documents the pilot and a numerical failure discovered during implementation.

## Results

Each primary case has one unit-mass triangular pulse and zero background. Its center is uniform on [0,1]. Each width uses a separate 1,000-center sample. The solver sees a common ceiling of 129 function calls and an absolute tolerance of 0.01. All primary tolerance-stopped runs in this table declared convergence. A false convergence means the declared integral was wrong by more than 0.01.

| Full width | Method | Mean calls | No query hit the support interior | False convergence | 95% Wilson interval |
|---|---|---:|---:|---:|---:|
| 1/128 | Plain | 6.14 | 97.4% | 987/1,000 | 97.8–99.2% |
| 1/128 | Scout 32 | 38.97 | 75.2% | 902/1,000 | 88.2–91.9% |
| 1/64 | Plain | 7.67 | 92.0% | 974/1,000 | 96.2–98.2% |
| 1/64 | Scout 32 | 42.08 | 49.0% | 807/1,000 | 78.1–83.0% |

Equal width weighting gives a paired risk difference of **−12.60 percentage points** (95% interval −14.04 to −11.16). The paired risk ratio is **0.871** (0.857–0.886), above the preregistered target of 0.50. Among discordant cases 252 favored scouting and zero favored plain. The interval uses within-width paired observations, with the widths held fixed. Across these same cases raising the initial stratum count from 8 to 16, 32 and 64 produced false convergence rates of 96.45%, 92.75%, 85.45% and 67.65%. These are secondary sensitivity measurements.

### Compare the cost of the answer

The early-stopped plain and scouting runs averaged 6.91 and 40.53 calls respectively. The table compares six policies using actual function evaluations. “Bad” counts any absolute error above 0.01, including results from methods with no convergence claim.

| Evaluation allocation on the 2,000 primary trials | Actual calls | Bad estimates |
|---|---:|---:|
| Forced adaptive, one initial panel | 129 | 116 (5.80%) |
| Forced adaptive, eight initial panels | 129 | 116 (5.80%) |
| Composite midpoint | 129 | 1,010 (50.50%) |
| One random point per stratum | 129 | 1,972 (98.60%) |
| Midpoint replay at plain / scout stopping costs | 6.91 / 40.53 on average | 1,999 / 1,990 |
| Stratified replay at plain / scout stopping costs | 6.91 / 40.53 on average | 2,000 / 1,996 |

Matched replays give each baseline the exact adaptive call count for that input. Because the count includes information from adaptive stopping, this comparison describes cost strata and cannot serve as an independently executable stopping policy. At width 1/64, midpoint missed tolerance on only 18 of 1,000 cases, compared with 977 for a stratified draw. The regular grid nearly matches two nodes per full support width, which numerically favors this triangular profile. At width 1/128 the same midpoint budget missed tolerance on 992 cases. A rule's ranking depends on support, profile and grid spacing.

### Why more calls can help, and why a hit can still fail

For m equal grid intervals and full support width w ≤ 1/m, a uniform center lands within w/2 of an initial node with probability m·w. Interior nodes each cover center length w and the two boundary nodes each cover w/2. For m=32 the predicted initial no-hit rates are 75% and 50% for the two primary widths. The observed 75.2% and 49.0% agree closely. On a zero background, a miss on this initial lattice stops the solver immediately.

Encountering the pulse also does not ensure an accurate integral. For primary-triangle-128-1-0-0002 the scout hit support and stopped at 61 calls. Its embedded indicator was 0.009950, while its actual error was 0.014981. The Richardson correction is calibrated for smooth asymptotic error and can underestimate error on unresolved slopes and corners. Reproduce all 61 queries with the trace command or open the [saved examples](evidence/traces.json).

### New shapes and difficult placements

At cap 129, false convergence on the 64 held-out asymmetric Beta(2,5) centers per width was:

| Full width | Plain | Scout 32 | Bad estimates, forced scout at 129 calls |
|---|---:|---:|---:|
| 1/1024 | 64 | 64 | 59 |
| 1/128 | 64 | 60 | 9 |
| 1/64 | 63 | 55 | 0 |
| 1/16 | 60 | 41 | 0 |

Each held-out pulse sits on a positive slope. The 48-cell breadth experiment additionally crosses three shapes, four widths, two backgrounds and one/two independent peaks. At the same 129 calls the forced scout missed tolerance on 211/768 single-peak cases and 477/768 two-peak cases. A query that hits one peak can leave a second peak unseen. The deterministic edge tests include a triangle centered at zero with clipped truth 0.5, recovered in 53 calls by the scout. The smooth controls (constant, linear, cubic, exponential) all met tolerance for both early-stopped policies at every cap. Each budget reused the same cases, so the four budgets do not supply four independent samples.

## Algorithms and ground truth

Gander and Gautschi present a recursive adaptive Simpson method. Here a global priority queue chooses the leaf with the greatest embedded indicator, and the stopping test sums the indicators over all leaves. [Adaptive Quadrature—Revisited](https://www.cs.purdue.edu/homes/wxg/selected_works/section_07/160.pdf)

For each leaf panel [a,b], S is Simpson's estimate on the entire panel and H is the sum of the two half-panel estimates. The leaf estimate is H+(H−S)/15 and its error indicator is |H−S|/15. The global indicator sums the leaf indicators. The adaptive solver splits the leaf with the largest indicator. Ties favor larger leaves, then the leftmost leaf. The initial five-point panel or eight adjacent panels use 5 or 33 unique nodes. Every bisection evaluates four fresh points through the function-value cache. Initial scout values enter nonoverlapping integration panels. The forced variants continue until another four calls would exceed the cap. A leaf at floating-point resolution stays in the integral while other leaves can refine.

Composite midpoint uses (i+1/2)/n. Stratified sampling uses (i+Uᵢ)/n for independent uniform Uᵢ. Each fixed comparison receives the same interval, evaluation ceiling and hidden realization. These methods make no tolerance declaration. A reproducible SHA-256 stream key separates case-location and stratum-jitter randomness.

A pulse has center c, full width w, left endpoint l=c−w/2, and normalized coordinate t=(x−l)/w. If q integrates to one on [0,1], its density is q(t)/w and its domain integral is F((1−l)/w)−F(−l/w). Clip F to zero below 0 and one above 1. The profile vanishes outside the open support. Multiple pulses have equal weights.

| Shape | q(t) on the open support | F(t) on [0,1] |
|---|---|---|
| Triangle | 4 min(t,1−t) | 2t² below 1/2, otherwise 1−2(1−t)² |
| Box | 1 | t |
| Raised cosine | 1−cos(2πt) | t−sin(2πt)/(2π) |
| Asymmetric beta | 30t(1−t)⁴ | 1−(1−t)⁵(1+5t) |

The sloping background 1/4+3x/4 contributes exactly 5/8. Analytic references are computed by the experiment harness after solving. The solver API accepts a callable and sampling parameters. Tests cross-check clipping using an independent dense midpoint calculation over intersected support.

## Reproduce and inspect

```sh
python -m unittest -v
python experiment.py run --out reproduced
python analyze.py --out reproduced
python verify.py --out reproduced
```

The runner writes 3,832 case definitions and 105,968 trial rows. The default output directory is evidence. To regenerate the optional figure, install the pinned plotting dependency and pass the same output directory.

```sh
python -m pip install -r requirements-figure.txt
python figure.py --out reproduced
```

| File | How to use it |
|---|---|
| [cases.csv.gz](evidence/cases.csv.gz) | Analytic truth, shape, centers, width, background and split for every synthetic input. |
| [trials.csv.gz](evidence/trials.csv.gz) | Join on id. Includes cap, charged calls, estimate, indicator, absolute error, status, bad, false_success and hit. Empty false_success means the method made no tolerance claim. |
| [summary.csv](evidence/summary.csv) | Filter by split, denominator (reciprocal full width), shape, peaks, slope, cap and method. Contains event rates, mean calls, mean/median/90th-percentile absolute error and Wilson limits. |
| [result.json](evidence/result.json) | Paired primary comparison, confidence intervals, case counts and a hit-but-wrong trace ID. |
| [tests](evidence/tests.txt) · [archive audit](evidence/verify.txt) | Regression suite and row-level checks over each method, case and cap, including 43 replayed traces. |

The Wilson limits in the summary file have a repeated-random-sampling interpretation within an iid location cell. Treat intervals on deterministic stress cases and controls as descriptive output only. Held-out and breadth cells are small. All observations come from simulated finite families, and all cost figures count scalar function calls. Runtime, high-dimensional integrals, singularities, signed cancellation, noisy observations and user-supplied breakpoints are outside the tested conditions. A deterministic algorithm that stops after finitely many samples can leave an open interval between nodes. A sufficiently narrow positive compact pulse there produces the same observations as zero and a different integral.

## Reference context and credit

SciPy's adaptive integration manual includes a step function whose estimate and reported error both become zero as the domain widens. That example motivates the trial endpoint used here. [SciPy quad manual](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.quad.html)

QUADPACK's DQK21 source documents a 21-point Kronrod rule embedding ten Gauss nodes. It provides a concrete second example of estimating local error from shared finite samples. This experiment implements its own Simpson pair. Its measured frequencies apply to the policies defined above. [Piessens and de Doncker, DQK21](https://netlib.org/quadpack/dqk21.f)

SciPy's QMC integration reference distinguishes the number of independent randomized estimates from the points per estimate and counts their product as total cost. That accounting motivated the explicit per-call comparisons here. Our randomized baseline uses one jittered point per one-dimensional stratum. [SciPy qmc_quad manual](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.qmc_quad.html)

Original project code, synthetic data and figures are released under the [MIT license](LICENSE). The cited sources are linked for context. SciPy is distributed under its [BSD license](https://github.com/scipy/scipy/blob/main/LICENSE.txt). No SciPy or Netlib code or constants are bundled.

## A certificate when a slope bound is known

The embedded indicator in the experiment can vanish between samples. If an external physical or mathematical argument gives a global Lipschitz constant L, the same point samples support a sharp integral interval. Run `python certificate.py examples/hidden-nodes.csv --slope-limit 16`. Five evenly spaced zeros allow every integral from −1 to 1 under that slope constraint, including both endpoints. Reducing the spacing reduces uncertainty. The observed slopes alone do not establish a global L.

For two successive observations (a,u) and (b,v), let h=b−a. The upper curve is the minimum of u+L(x−a) and v+L(b−x); the lower curve is the maximum of the two downward cones. Both are feasible, piecewise-linear curves, and adjacent curves meet at their sampled endpoints. Integrating these two envelopes gives trapezoidal area h(u+v)/2 plus or minus (L²h²−(v−u)²)/(4L). A zero slope bound admits only constant samples. Inconsistent slopes and missing endpoints are rejected. This post-study exact-rational tool uses extra information and is outside the preregistered comparisons. [Verified examples](evidence/v3-certificate.txt)
