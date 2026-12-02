# Curve Budget experiment design

A chart client has a hard vertex limit and readers look for short incidents in telemetry. Under that limit, does keeping each event apex also keep the reconstructed signal accurate? Compare three index-selecting rules at identical budgets. The study uses generated traces with known event indices and configurable phase, which lets a reader find alignments where a ranking reverses.

## Prior work consulted

- Steinarsson's reference implementation averages the next bucket and selects the current candidate forming the largest triangle against the previous winner. Its chart plugin provides a selector. Here the deliverable is an adversarial, exactly budget-matched measurement of signal and chart error. [Flot downsample source, lines 27–88](https://github.com/sveinn-steinarsson/flot-downsample/blob/master/jquery.flot.downsample.js)
- Jugel et al. derive an upper bound using first, last, minimum and maximum within a pixel column under specified rasterization assumptions. Our extrema rule uses equal-count buckets and two representatives. Its error is an empirical question. [M4, §4.4](https://datavis.cs.columbia.edu/files/papers/m4.pdf)
- Van Der Donckt et al. evaluate visual representativeness and stability under different renderers and drawing properties. Here we use a specified two-color raster and additionally measure interpolated values and retention of known event apices. We restrict conclusions to those metrics. [Data Point Selection for Line Chart Visualization](https://arxiv.org/abs/2304.00900)

## Probe before implementation

At integer times 0…16, set y[3] to one and all other values to zero. Compare three five-vertex polylines by linearly interpolating at every input time. Uniform indices (0,4,8,12,16) miss the apex and yield RMSE 0.2425. Indices (0,3,8,12,16) retain it yet increase RMSE to 0.3214. Bracketing the apex with (0,2,3,4,16) yields zero error. These are illustrative manual choices. They motivate testing a scoring disagreement without predicting the full-algorithm rankings.

## Implementation and checks

1. V0 runs the impulse experiment end to end with explicit indices and emits a machine-readable witness.
2. V1 reads one series from CSV, selects exactly k source vertices, and returns their indices and scores. Use integer bucket edges, reserve both endpoints, handle ties deterministically, reject malformed values and budgets. Pin invariants and hand-computed scores in tests.
3. Generate repeatable traces spanning isolated triangular impulses and sine waves, with width or frequency, phase, and budget as separate factors. Save all per-case scores and representative traces with method selections. Report matched comparisons, rate denominators, and counterexamples. Keep ground-truth sine turning points and injected impulse apices distinct.
4. V2 addresses independent review with regressions. V3 follows the largest remaining research gap discovered in the results. Rebuild the study and run tests before publishing each revision.

## Scoring

Keep interpolation RMSE in source y units. Report a fixed-camera shape error as the symmetric difference of binary line pixels divided by their union. Use original trace axes for all comparisons. Event recall counts selected apex indices for injected pulses and is undefined for sinusoidal traces. All selectors receive the same input and vertex budget, and none can inspect the known event labels.

## Prespecified experiment

Use 257 regularly spaced samples and budgets 5, 8, 16, 33, and 65. Vary symmetric pulse half-width over 1, 2, 4, and 8 sample intervals. Put alternating positive and negative pulses at centers 31, 86, 141 and 196, moving all four right by phase offsets 0 through 7 samples. Vary the sinusoid independently over 2, 8, 16 and 32 cycles in 256 intervals with eight starting phases spaced one eighth cycle apart. This makes 320 matched cases and 960 method evaluations. Store raw rows for every cell. Report ties separately using an absolute tolerance of 1e-12 in dimensionless comparisons; the synthetic y amplitudes are order one. Count matched cases without interpreting phase offsets as independent random samples.

- **H1.** Across pulse cases, paired extrema have greater average apex recall than uniform selection.
- **H2.** At least one pulse case has higher apex recall and higher RMSE for paired extrema compared with uniform.
- **H3.** On at least one matched sine case the rankings of LTTB and paired extrema by pointwise RMSE and fixed-camera shape error disagree strictly.

Use a 96 × 40 binary raster, round scaled vertices to nearest pixel (ties upward), and apply integer Bresenham segments to both polylines. Changing display size, thickness, anti-aliasing or event definitions could change the outcome. Publish each hypothesis as supported or contradicted on this grid, including case counts and at least one reproducible witness for each observed reversal.
