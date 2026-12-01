# Stage evidence

## V0 · Verify the estimator definition

The high-risk distinction is the stride of successive starts and whether a gap shifts alignment. Hand-worked results for a six-sample trace appear in the design. The initial test run had no estimator module. After implementing the frequency-domain calculation, both hand fixtures and the independent phase second-difference oracle passed across 3 record lengths and every admissible scale. Drift, final-start inclusion, missingness, invalid input and CSV alignment checks passed. The actual first run is in [v0-tests.txt](../evidence/v0-tests.txt). Recheck with `python -B -m unittest -v test_clockscatter`. This phase did not assess estimator efficiency.

## V1 · Paired empirical study and user workflow

Implemented the trace CLI and deterministic four-model experiment. Each of 512 innovation vectors feeds both methods at seven averaging times. The protocol hash before implementation was b0455d383bef620d9a451e3047fbfa7ffbad24826081b553ca1bad12e573ce24 (SHA-256). All four preregistered criteria were met. The full 28,672-row record, 56-cell summary and outcome values are in [frozen](../evidence/frozen). The raw-data test recomputes means, estimator variances, valid start counts and the primary ratio from compressed rows. The user example reproduces 3 versus 2 terms at m=2. The comparative figure was rendered from summary.csv. Recheck using the commands in the README. V1 quantifies empirical efficiency and finite-mask support. In particular, at m=64 the empirical random-walk variance ratio exceeded 1. This single generation scheme and trace length do not establish a universal ordering.
