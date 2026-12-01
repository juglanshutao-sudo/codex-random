# ClockScatter experiment protocol

Frozen 2026-12-01 before executing either estimator on simulated samples.

## Research question

How much does sliding the start of an Allan-variance term one sample at a time change its bias and run-to-run variance on the same oscillator trace? How do repeated missing samples change the available data at long averaging times?

For equally spaced fractional-frequency samples y, choose m samples per average. For each admissible start, take the difference d between two adjacent block means of length m. The estimate is the average of d²/2. The overlapping method uses every start. The conventional nonoverlapping method advances starts by m from index zero. Consecutive terms of even the latter share a mean. A trace of length N thus gives at most N−2m+1 or floor(N/m)−1 terms. Drop any term with a missing sample anywhere in either block and keep the original grid and alignment. A trace with zero terms has an unavailable estimate.

## Paired design and models

Use 512 independently generated base traces, each with N=256 samples at a nominal 1 s interval. Generate one standard normal increment vector per replicate using Python random.Random(550501 + replicate_index).gauss(0,1), indexed from zero. Reuse that vector to create all four configurations. All methods and averaging factors within a replicate see identical inputs for each configuration. This unit variance is for normalized illustrative fractional frequency. Times m are 1, 2, 4, 8, 16, 32 and 64 seconds.

| Configuration | Construction | Expected Allan variance |
| --- | --- | --- |
| White FM | Independent standard normals | 1/m |
| Random-walk FM | Cumulative sum of the same innovations, starting with the first innovation | (2m²+1)/(6m) |
| Constant offset | Add 1000 to every white sample | 1/m |
| Periodic gaps | Remove white samples at indices 23, 71, 119, 167 and 215 | 1/m wherever a term survives |

The white result follows from independent adjacent means with variance 1/m each. For the discrete random walk, the difference weights successive innovations with coefficients 1,2,…,m,…,2,1 divided by m. Half the sum of squared weights is the target above. Adding a constant cancels in exact arithmetic. Missingness is fixed by time independently of values. Gaps preserve expectation for any valid white-FM term. We do not infer behavior under value-dependent censoring.

## Preregistered tests

- **H1 (precision)** For complete white FM at m=8, the across-replicate sample variance of overlapping estimates divided by that of nonoverlapping estimates is at most 0.75.
- **H2 (calibration)** For both estimators and both complete stochastic models, the absolute relative bias of the Monte Carlo mean is at most 5% at each of m=1, 8 and 32 (12 cells).
- **H3 (loss of support)** Under periodic gaps at m=16 the overlapping estimator yields a strictly larger count of complete terms than the aligned estimator, with both counts positive, for every replicate. At m=32 neither gives an estimate.
- **H4 (offset control)** For every estimator, m and replicate, adding the offset changes the estimated variance by at most 10⁻¹⁰ in absolute units.

Record every replicate, method, m, scenario, estimate, total candidate starts and usable starts. Publish the across-replicate mean, sample variance (denominator R−1), relative bias, MC standard error of the mean, and counts of evaluable traces. Variance means variability of the *variance estimator* across replicate traces. The Allan variance itself is the estimated stability of one trace. Keep missing results explicit. Report each hypothesis as supported or unsupported at its frozen thresholds, including the worst H2 cell. No winner is predicted across every m or noise type. The thresholds are descriptive tests of a controlled finite simulation.

## Prior work and design choices

- W. J. Riley, NIST SP 1065, §§5.2.2–5.2.3. Equation (10) gives the overlapping sum directly in fractional-frequency samples. Its finite sample limits determine both the last legal start and the complete-record candidate counts. [Handbook of Frequency Stability Analysis](https://tf.nist.gov/general/pdf/2220.pdf)
- AllanTools documents both frequency and phase inputs and returns deviation plus the number of pairs. Its implementation sets stride m for classic ADEV and stride 1 for OADEV. ClockScatter uses these starting grids, returning variance as its primary quantity to permit a direct expectation comparison. [API documentation](https://allantools.readthedocs.io/en/latest/functions.html) · [Implementation](https://github.com/aewallin/allantools/blob/master/allantools/allantools.py)
- W. J. Riley describes how interpolated gaps and implicit phase conversion can distort frequency stability estimates. ClockScatter keeps missing positions and evaluates complete terms in the frequency domain. The repeated-gap fixture isolates the loss of support without guessing the missing signal. [Gaps, Outliers, Dead Time, and Uneven Spacing in Frequency Stability Data](https://www.wriley.com/Gaps.htm)
