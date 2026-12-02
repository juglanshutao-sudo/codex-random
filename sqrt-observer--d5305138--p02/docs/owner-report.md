# Owner report · V1

**Entry points.** `sqrt_observer/__main__.py` exposes run and study. `core.py` implements all three filters. `reference.py` builds 70-digit independent covariance posteriors by LU solves. `experiment.py` handles shared simulations, stopping, error and CPU accounting. `study.py` implements pairing, aggregation and rendering. Design, reference reading and full matrix precede primary implementation in `docs/design.md`.

**Verification.** `python tests/probe_qr.py` yielded maximum gain difference 1.10e-6. `python -m unittest discover -s tests -v` passed four tests. The two-observation check conditions a stacked joint Gaussian without recursive filtering, including gain orientation, reference, and nonidentity coordinate transform. `python -m sqrt_observer run examples/model.json examples/observations.csv --out evidence/example` accepted all 32 observations. `OPENBLAS_NUM_THREADS=1 python -m sqrt_observer study --out evidence/study` generated cases.json, steps.csv.gz, verdicts.json and errors.png. Ran the matrix twice; both runs returned identical hypothesis ratios and failure counts. Pillow/visual inspection of the rendered PNG confirmed four panels, shared row scales, failure annotation and unobstructed legend after repositioning. No browser screenshot or independent visual review claimed.

**Measured outcomes.** 288 runs, 9,090 accepted steps, four subtractive raw float32 failures (e=4 stopped at step 1; e=8 at step 2; both seeds, separation and noise both .001). Both hypotheses have 8/8 completed pairs. H1 median Joseph/QR covariance-error ratio 46.793 supports ≥10; H2 median normalized state-error ratio 34.283 rejects ≤2. Normalized example, seed 17 and low noise, temporal median errors:

| Algorithm | State | Covariance | Gain |
|---|---:|---:|---:|
| QR | 5.73e-6 | 5.19e-6 | 2.19e-5 |
| Joseph | 3.59e-4 | 1.22e-4 | 1.80e-4 |
| Subtractive | 3.44e-4 | 2.07e-3 | 2.06e-3 |

High-noise raw e=4 reverses the QR/Joseph covariance ordering (see README). Latent-state distances remain separate. With OpenBLAS single-threaded, median of per-completed-case mean CPU times was approximately 104/50/46 μs per step for QR/Joseph/subtractive, respectively. This includes Python dispatch and QR covariance reconstruction. Two QR factorizations plus a triangular solve versus one Cholesky and two triangular substitutions per successful dense step. This is a single-host simulation. Timing varies between executions. Dependencies measured: Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, mpmath 1.3.0, Matplotlib 3.10.8.

**Limits.** Three states, two sensors and 32 steps only in published grid. No flight, fixed-point, hard-real-time or nonlinear validation. There are only two independent random seeds. Equal normalized cases and observation-independent covariances duplicate entries per frozen protocol. Arithmetic results close to binary64 precision lose resolution when the reference is exported. Sources and method are established; experiment measures their interaction with this specific representation. Possible V3 would independently replay high-precision dynamics on rounded coefficients to separate input quantization from recursion. Independent V2 review pending.
