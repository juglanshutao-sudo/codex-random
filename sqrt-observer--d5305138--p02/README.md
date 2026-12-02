# Sqrt Observer · 平方根观测器

Measure how much finite precision changes a linear Gaussian posterior when a position/velocity/bias model is expressed in different units. Compare a QR square-root filter with a Joseph covariance update and a subtractive update on identical observations. All three return the actual Kalman gain. Independent 70-digit covariance arithmetic supplies the numerical reference.

![State and covariance errors for both representations](evidence/study/errors.png)

## Reproduce

From this directory, in a Python environment (tested on 3.12):

```bash
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
python -m unittest discover -s tests -v
python -m sqrt_observer run examples/model.json examples/observations.csv --dtype float32
python -m sqrt_observer run examples/model.json examples/observations.csv --method joseph --coordinates normalized --out joseph-output
python -m sqrt_observer study --out study-output
```

`run-output/trajectory.json` contains each accepted posterior state x, covariance P, gain K, prior-predictive innovation, minimum eigenvalue and separate relative state/cov/gain errors. `status.json` reports dtype, operation counts per accepted step, CPU ns and first failure with one-based step. Exit codes 0/1/2 indicate completed run/filter stopped/input or I/O error. Study exits successfully when all planned cases have recorded outcomes, even with stopped runs. Choose a fresh output directory to keep prior files.

## Input contract

Model JSON gives physical/characteristic-unit state mean x (n), transition F (n×n), sensor H (m×n), initial factor L (n×n), process factor G (n×q, including rank deficient), and full-row-rank square measurement factor V (m×m). Each covariance is its factor times its transpose. The optional positive vector scale defines encoded state diag(scale) x. The normalized method uses the supplied physical model directly; the raw method transforms F, H, L, G and x before casting. Users must choose the physical units in the input themselves. CSV starts with z0,z1,... in sensor order and contains one complete finite observation per row. Each row advances F once before conditioning. The model is linear time invariant and uses independent Gaussian process/measurement noise. There is no control input or missing-data model.

## Published matrix

The frozen design and definitions are in [docs/design.md](docs/design.md). The 288 runs produced 9,090 accepted steps. Both QR and Joseph completed every case. Four raw float32 subtractive runs stopped at the physical covariance eigenvalue threshold. [All cases and prefix lengths](evidence/study/cases.json) · [Per-step errors including latent-state distances](evidence/study/steps.csv.gz) · [Hypothesis outcomes](evidence/study/verdicts.json).

| Frozen comparison on near-redundant float32 cases | Median Joseph error / QR error | Outcome |
|---|---:|---|
| H1, raw coordinates, covariance, threshold ≥10 | 46.79 | Supported on this grid |
| H2, normalized coordinates, state, threshold ≤2 | 34.28 | Rejected on this grid |

These ratios summarize the eight specified paired cases per hypothesis, including both noise levels. Normalization removes the coordinate exponent, so H2 has duplicated normalized scenarios. Covariance is observation-independent and hence repeats across seeds. The grid is descriptive. In the raw e=4, separation=.001, noise=.1 example Joseph covariance error was **smaller** than QR (3.36e-7 versus 6.83e-7). The numerical state errors compare with the computed exact-model posterior. Distance to simulated truth includes measurement noise and appears separately. Finite-precision effects depend on geometry, measurement conditioning, units, BLAS and precision. See [owner report](docs/owner-report.md) for cost and limits.

## Implementation

Filter state stores a single posterior factor or covariance. QR predictor triangularizes [F L, G] transposed; correction triangularizes the transpose of the joint factor with block rows [V, H Lprior] and [0,Lprior]. Normalizing QR diagonal signs yields joint lower factor with diagonal blocks N and Lpost and lower-left block B. Solve K N = B by triangular substitution. Explicit posterior P in QR is only reconstructed for reporting. The covariance methods symmetrize the innovation covariance before Cholesky solve and symmetrize the posterior before storage. No method receives jitter. Filter input/operation dtype is checked on each accepted step; physical-coordinate diagnostics and relative-error reporting use binary64. Runtime includes covariance reconstruction and innovation checks inside step, excluding the reference and plotting.

The published examples and software were written for this study. Reading scope and source attributions are recorded in the design. Navigation history motivates the problem; these data are synthetic.

## V3 · Where does the error enter?

```bash
OPENBLAS_NUM_THREADS=1 python -m sqrt_observer attribution --out attribution-output
```

A separate 36-case experiment replays 16 observations per condition. It compares the desired physical posterior, a posterior from the **actual cast model and observations**, and filter output. All three are expressed in common physical units. The two signed differences give input-representation and recurrence contributions; their norms can reinforce or cancel. The rows include their cosine as well as the total norm. See [frozen protocol](docs/attribution-protocol.md), [case inputs](evidence/attribution/inputs.json), [stored parameters and PSD audits](evidence/attribution/cases.json), [per-step attribution](evidence/attribution/attribution.csv), [dominance counts](evidence/attribution/dominance.json), and [summary](evidence/attribution/summary.json).

In raw float32 at scale exponent 4 and noise .001, arithmetic exceeded input-representation covariance error at all 16 steps for both QR and Joseph. The temporal median arithmetic and input contributions were 2.07e-5 and 3.51e-8 for QR, and 2.71e-3 and 5.50e-8 for Joseph. The stored initial covariance differs between these algorithms. An additional exactly representable common-model control removes that difference. There, Joseph's median float32 covariance error was **6.89e-8**, smaller than QR's **7.80e-8**. These observations concern the stated short sequences.

For the deliberately rank-deficient prior, float32 Joseph and subtractive stored an initial dense covariance with an exactly negative principal determinant. Both production trajectories still passed the tolerance-based runtime checks. Their total output errors remain available, with input/recurrence attribution left blank because there is no valid Gaussian represented-model reference. Results and failures from V1 remain in their original files.
