# P04 · Independent method review

Reviewer: P02 owner, with no P04 implementation changes. Frozen V1 tree `78fc7d6e868ed62ab7b24c5c409e88627248bcbc`, CPython 3.12.14 / Linux x86_64. Scope: estimators, sampling, data independence, paired loss statistics, numerical evidence.

## Commands and observations

From the frozen snapshot, `python -B -m unittest -v` passed 6 tests. `python -B observatory.py study /tmp/p02/p04-replay` produced 7,680 trial rows. `diff -qr evidence/reference /tmp/p02/p04-replay` returned success: all four regenerated files matched byte-for-byte.

An independently written standard-library probe regenerated SHA-derived stream seeds, redrew every observation by binary search over cumulative weights, reconstructed the entire count vector, and checked each row's unseen mass plus three estimators to 1e-14. All 7,680 stream identifiers were unique. For all 30 paired contrasts the mean and endpoints using sample SD divided by sqrt(512) matched to 1e-14. All methods use the same realization within a replicate.

| Head80 cell | Baseline | Mean singleton loss minus baseline | 95% MC interval |
|---|---|---:|---|
| n=1 | empirical | +0.291853 | [0.237282, 0.346424] |
| n=32 | empirical | −0.027655 | [−0.028319, −0.026991] |
| n=32 | uniform model | −0.498111 | [−0.501381, −0.494840] |

H2 and H3 use the preregistered direction and cells. Input probabilities are accessible to the simulation oracle. Estimator inputs are counts including catalogued zeroes. The support-uniform baseline additionally relies on a known catalogue size. These are plausible conditional comparisons for the stated distributions. Monte Carlo uncertainty describes repeated replicate means.

## Finding for V2, pending independent retest

The V1 protocol promises comparisons with finite-population occupancy calculations, but the three output tables and tests carry only simulated quantities. This prevents checking a sampling bias with a non-sampling oracle. For example, summing p(1−p)^32 gives exact expected missing mass 0.1806512673722673 for head80; the raw replicate mean is 0.18074776785714286. Implement a reproducible exact expectation diagnostic per cell (and singleton bias if supported), include an observed value and Monte Carlo scale, and validate on an enumerated small support. The simulation and contrast computation passed; the promised analytic cross-check remains open at V1.
