# Gibbs Margin

How much edge detail does suppressing out-of-range overshoot cost? For a 50% duty pulse at highest harmonic 31, the ordinary partial sum exceeded the unit plateau by **8.97%**. Fejér averaging kept the samples within the pulse range, while the measured 10–90% rise width grew from **0.01393 to 0.03346 turns**. With a pulse just 1/32 of a period wide, the averaged signal peaked at **0.774**, below the 90% threshold.

![Square-wave reconstruction and rise width across four harmonic budgets](evidence/step-response.png)

## Run it

From this directory, use Python 3.10+ and NumPy. The recorded environment was CPython 3.12.14, NumPy 2.3.5 and Matplotlib 3.10.8. A fresh environment can install those tested package versions with Python 3.12. The main CLI requires only NumPy. The figure script also requires Matplotlib.

```sh
python -m pip install numpy==2.3.5 matplotlib==3.10.8
python margin.py compare --duty 1/32 --budget 31 --points 16384
python margin.py experiment reproduced
python figure.py reproduced reproduced/step-response.png
```

The comparison prints two JSON records. The experiment writes four CSV tables and a pass/fail JSON record. An empty CSV crossing or width, represented by JSON null in the comparison, indicates that the threshold was unresolved. An experiment with a failed hypothesis or witness exits with status 1. Generated results use the requested output directory and replace the named tables on rerun.

For custom comparisons with fewer than 64(K+1) points, each record also reports a `width_check` at 64(K+1) points, its change from the requested grid and whether both grids agree on threshold availability. At duty 1/3 and K=14, increasing from 30 to 960 samples changed the hard-cutoff width from 0.04516 to 0.02970 turns. The 2K+2 minimum represents the retained frequencies but can give coarse linear interpolation. At or beyond 64(K+1) the status is `single_grid`. This threshold controls when to offer a second estimate. Neither grid supplies a guaranteed crossing error. Run `python review_checks.py` to reproduce both review examples.

## Measurement

The unit pulse occupies phases from zero to its duty fraction. Both methods use the same analytic complex coefficients, obtained by integrating the pulse against exp(−2πikx). Its DC term is d. For k>0 the coefficient is d·sinc(kd)·exp(−iπkd), where sinc(t)=sin(πt)/(πt). The ordinary sum retains harmonics 1 through K. The Fejér mean of the K+1 partial sums S₀ through S_K gives each of those modes weight 1−k/(K+1). Because its convolution kernel is nonnegative and integrates to one under normalized measure, this average stays between the original waveform’s bounds in exact arithmetic.

Excursion measures departure from **either** plateau, max(0, maximum−1, −minimum), in units of the jump. Width in turns is the distance between the interpolated upward crossings of 0.1 and 0.9 closest to the leading edge within the window between the adjacent plateau centers. The global extrema come from a uniform grid covering one period. Plateau-center samples supplement the crossing search. Both grids and all conditions appear in the data.

| Duty | Highest harmonic | Hard cutoff excursion | Fejér excursion | Hard cutoff width | Fejér width |
|---:|---:|---:|---:|---:|---:|
| 1/2 | 15 | 0.09014 | 0 | 0.02785 | 0.06713 |
| 1/2 | 63 | 0.08953 | 0 | 0.00697 | 0.01672 |
| 1/3 | 31 | 0.09521 | 0 | 0.01415 | 0.03348 |
| 1/32 | 31 | 0.17882 | 0 | 0.01361 | unresolved |

These examples use 16,384 grid points. Across all conditions, doubling the grid changed sampled excursion by at most 1.21×10⁻⁷ and available width by at most 1.02×10⁻⁶ turns. Both grids agreed on threshold availability. The square wave has an independent peak witness at x=1/[2(K+1)] for odd K. Quadrature of the closed-form spatial derivative and direct Fourier synthesis agreed within 5.4×10⁻¹². The smooth sine of frequency 3 retained its amplitude under the ordinary sum and lost 3/(K+1) under averaging. Both preserved the constant control.

**Finite study conclusion.** All prespecified hypothesis checks pass on the three pulse widths, four cutoffs, two grids and controls. The averaged narrow pulse loses its upper threshold even with zero excursion. In-range ripples also escape the excursion metric. At duty 1/3 and harmonic 31, three successive exterior phases gave Fejér values 0.046234, 0.046269 and 0.046086. The middle value exceeds both neighbors. [Ripple measurements](evidence/v2-checks.json) Width interpolation and finite-grid extrema have discretization error. These deterministic synthetic shapes leave noise, measured coefficients and arbitrary waveforms outside the study’s scope.

## Evidence and provenance

- [Frozen criteria and three inspected sources](CONTRACT.md) include the MIT Fejér kernel and 0/1 Gibbs derivations and Harvey Mudd’s independent square-wave treatment. Compared with their single-wave examples this study varies duty, measures width and verifies smooth-mode bias. Those references provide broader theory.
- [All pulse conditions](evidence/pulses.csv), [smooth and DC controls](evidence/controls.csv), [analytical peak comparisons](evidence/witness.csv), [sampling sensitivity](evidence/sensitivity.csv) and [machine verdict](evidence/verdict.json).
- [Iteration record](ITERATIONS.md). Code, numerical fixtures and figure are original to this batch. Source papers were read for methods. No external signal files or source code were copied.

## Continuous excursion and full-period error

The `continuous` object in each custom comparison estimates how much excursion the grid could miss. In exact arithmetic a twice differentiable reconstruction g differs from its linear interpolant by at most max|g″|/(8N²) on a periodic N-point grid. For Fourier coefficients cₖ and method weights wₖ, summing 2(2πk)²|cₖwₖ| bounds max|g″| with phase in turns. Consequently the continuous excursion lies between the sampled value and that value plus the interpolation bound. These floating-point bounds cover the mathematical grid spacing error. Roundoff is additional. Fejér’s positive kernel gives the sharper theoretical excursion of exactly zero. The curvature estimate concerns **amplitude** and supplies no bound on threshold position. [Stony Brook AMS 527, piecewise interpolation error](https://www.ams.stonybrook.edu/~jiao/teaching/ams527/lectures/10_PiecewiseInterp.pdf)

Mean squared error measures fidelity over the whole period, including both plateaus and both edges. Orthogonality gives the hard-cutoff error as d(1−d)−2Σ|cₖ|² for 1≤k≤K. Averaging adds the energy 2Σ(1−wₖ)²|cₖ|² of the changes to retained harmonics. At half duty and K=31, Fejér averaging increased the integrated squared error from 0.00316526 to 0.00633154. This complements its improvement in range preservation. [MIT 18.103, Fourier orthogonality](https://math.mit.edu/~jerison/103/handouts/fseries1.pdf)

```sh
python review_checks.py
python continuous_checks.py reproduced/continuous.csv
```

The second command checks each Fourier error estimate against phase-space Gauss–Legendre integration, splitting panels at the jumps. It also tests a fourfold denser grid against the amplitude bound. The last pair of rows uses an extra 22%-duty case whose coarse Dirichlet grid misses an excursion visible on refinement. [All continuum checks](evidence/continuous.csv)

[Independent source review](reviews/literature.md) · [method review](reviews/method.md) · [reproduction review](reviews/reproduction.md)

## 本批次最终验收

版本 V3 的代码、修复项和独立复验记录可按提交追溯。[验收记录](reviews/README.md) · [批次报告](../_lab/batches/20261201-b19e74a3/report.md)
