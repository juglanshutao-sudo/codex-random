# P02 — Independent research B V3 delta review

- **Reviewer:** `/root/research_b`, original independent role B: implementation, fairness, numerical attribution and method boundaries.
- **Participation:** `implementation_participation=false`; no production, protocol, metadata or Git changes. I did not read or reuse A/C oracle implementations.
- **Verdict:** **pass** at the bound source. No unresolved Important/Critical defect was reproduced.
- **Actual review date:** 2026-12-02 UTC, with per-command timestamps in the evidence.
- **Reviewed / remote commit:** `eb665a5eafc64770f460865916af62aa43357839`.
- **Project tree:** `dfd8f6ae639098d849d948fabc8b97bb3fe29dcc`.
- **Canonical source SHA-256:** `2b623e5872147170b6adf0e21e979bf9737cc77c311172504f67811f41ec0556` (32 files).

## Delta scope, reading and visual first inspection

This review addresses the new actual-storage posterior and representation/arithmetic decomposition. The [historical B V1 review](research-b-v1.md) remains evidence for the unchanged QR/Joseph/subtractive core, fairness of scaling and dtype, shared stopping rule, failure costs and original 288-run study. I verified unchanged hashes for `core.py`, `reference.py`, `experiment.py`, `study.py` and the frozen original design. I did not infer V3 correctness from that earlier pass.

I read the entire attribution implementation, new protocol, new tests, CLI integration, original core and run/failure path, six stored input configurations, case/step/dominance/summary outputs, README and owner conclusions. I also opened the authored mpmath [precision and representation documentation](https://mpmath.org/doc/current/technical.html) (binary representation, decimal issues, and correctness limits) and Python's [Fraction documentation](https://docs.python.org/3/library/fractions.html) (construction from floats and exact rational values). These support the input-bit interpretation, not a performance claim. My new oracle uses the installed Python Fraction interface available before the newer documentation additions.

Before reading the V3 defence I opened the actual `evidence/study/errors.png`. The four panels clearly separate raw/normalized coordinates and state/covariance error; the selected case and failed subtractive prefix are explicit. It is a legacy error plot, not a new decomposition chart. My [initial observation](research-b-v3-evidence/visual-first.md) records that distinction. I rerendered and reopened the [same plot from my complete study replay](research-b-v3-evidence/legacy-study/errors.png), whose bytes match production. V3 attribution is assessed directly from its CSV/JSON.

## What the new implementation actually measures

Let A be the posterior of the binary64 physical input model, B the exact interpretation of the model and observations actually stored by a fresh tracker, and C the actual returned dtype arrays. All are converted to the same physical units. The implementation reports signed differences B−A and C−B, their separate relative norms, their cosine, and total C−A. It does not sum norms as though they were signed quantities.

The represented model uses the actual cast x/F/H/G/V and observations. For QR, its initial covariance is the exact Gram product of stored L; for the dense methods it is the already rounded stored dense C. Thus an initial QR-versus-dense comparison can include different represented models. The exactly representable dyadic control correctly removes that confound. The finite products `G@G.T` and `V@V.T` performed inside dense updates belong to recurrence arithmetic, since the stored model contains factors G/V; Joseph's correction also uses `(K V)(K V)^T`. V3 does not invent one pre-rounded dense R to describe all these uses.

Scale reversal interprets binary64 D exactly and performs arithmetic at high precision. For QR, C includes the finite Gram reconstruction exposed to the user, so its reconstruction error belongs to the arithmetic term. High-precision posteriors are not exported to binary64 before differencing; the final scalar diagnostic fields are exported afterward. The exact subtraction diagnostic avoids losing guard-bit differences. A zero closure residual is an algebraic consistency check; it alone would not establish that B is the correct stored model.

Exact principal-minor auditing distinguishes an invalid stored initial covariance from an invalid temporary Gram. If the initial dense representation is not a Gaussian covariance, the production acceptance/failure path remains authoritative, total error remains available, and representation/arithmetic fields are suppressed. It does not apply a floor, projection or jitter. This is appropriate attribution handling; it does not turn the existing tolerance-based runtime PSD gate into an exact PSD certificate.

## New execution and independent oracle

### Full public workflow and persistence

I executed the public `attribution --out` command in a fresh B evidence directory. It returned **36 cases, 560 accepted steps, one production stop, two invalid initial representations, 1680 metric rows and 1584 attributed rows**. The control input contribution and all reported signed closure residuals are zero. All five generated files (`inputs`, `cases`, `attribution`, `dominance`, `summary`) reproduce production byte for byte. I reopened every row, verified the stored array JSON recovers exact dtype bits, checked accepted prefixes and every missing attribution field, and recomputed all dominance counts.

The two invalid float32 dense-prior runs still have 16 accepted steps each under the legacy tolerance rule, giving **96 retained total-error rows with blank attribution**. The one stopped near-redundant subtractive run contributes no accepted rows. Neither condition is silently discarded. See [replay-audit.json](research-b-v3-evidence/replay-audit.json) and the complete [attribution output](research-b-v3-evidence/attribution/summary.json).

### Exact rational joint-Gaussian conditioning

My new [exact_storage_oracle.py](research-b-v3-evidence/exact_storage_oracle.py) lifts every binary input, scale and returned value to `Fraction`. It computes the full joint covariance of four successive observations and the final state from powers of F and independent process covariances. It uses exact rational Gauss–Jordan inversion of the complete observation covariance. The last observation block of the full conditioning weight supplies the gain. This does not call the production recursive reference to construct the oracle.

I compared the oracle's desired and represented state/covariance/gain with the 90-digit reference, and recomputed the signed diagnostic norms from exact rational differences. I checked five conditions × two dtypes × three methods = **30 combinations**, covering the low-noise raw case, common dyadic input, invalid prior, a new nonbinary scale `[3.1,0.7,1.3]`, and a new rank-one-process boundary. There are **348 accepted step/metric comparisons**; the failed run and invalid-reference cases retain their proper statuses. The largest high-precision-reference relative discrepancy was **3.2456e-86**; exported metrics agree within the recorded tolerance (maximum normalized discrepancy 1.10e-27). Exact signed rational closure also holds. The final oracle independently tests all principal minors of each 2×2/3×3 dense initial covariance with explicit formulas; it does not assume validity from production's audit.

The four-step exact rational oracle complements, rather than substitutes for, the complete 16-step production experiment. Its inputs, outcomes, negative determinants and failure prefix are retained in [exact-storage-results.json](research-b-v3-evidence/exact-storage-results.json). The initial probe version and its raw logs are retained; the final run adds explicit 3×3 determinant checks.

### New process-noise boundary

I introduced zero initial covariance and rank-one process factor `G=[[1],[0.09]]`, with F=[[1,.25],[0,1]], H=[1,.5], V=[.5] and four nonzero observations. In float32 the dense temporary Q has exact determinant **−488217/1125899906842624**, while the actual stored-factor Gaussian model remains valid and the stored prior is exactly zero. Both dense methods correctly retain attribution; all three methods complete the four steps. My rational model validates those contributions. This checks the crucial converse of the published invalid-prior case: a bad temporary must not incorrectly suppress valid input-model attribution.

The published invalid initial dense covariance has the same exact negative determinant. The separate QR representation remains an exact factor Gram and is valid. I verified the suppression and the retained total output independently, without replacing the negative determinant by zero.

### Regression and actual data conclusions

All eight supplied tests pass. I also reran the unchanged full **288-run legacy study**, obtaining 9090 accepted steps and four retained failures. All non-timing case fields, decompressed step data, verdicts and the plot match production. The original descriptive H1 ratio 46.793158 and rejected H2 ratio 34.283438 are unchanged; duplicated normalized conditions and observation-independent covariance entries remain duplicated descriptive entries, not independent replications.

Recomputing V3 covariance medians from the reopened CSV gives:

| Float32 condition / method | Representation contribution | Arithmetic contribution | Total error |
|---|---:|---:|---:|
| Low noise, raw e=4, QR | 3.5068584e-8 | 2.0736880e-5 | 2.0706724e-5 |
| Low noise, raw e=4, Joseph | 5.4986207e-8 | 2.7117927e-3 | 2.7118447e-3 |
| Common dyadic, QR | 0 | 7.8034006e-8 | 7.8034006e-8 |
| Common dyadic, Joseph | 0 | 6.8941749e-8 | 6.8941749e-8 |

These support the stated sequence-specific arithmetic dominance and the retained counterexample where Joseph has lower covariance error. Different represented priors are disclosed, and no between-method aggregate combines them as a pure arithmetic-method experiment. One paired observation sequence, temporal steps and covariance repetitions do not establish a population effect.

## Findings and limits

**No actionable Important/Critical findings.** No owner correction is pending for role B. The new mechanism substantively separates representation from recurrence and correctly retains invalid-model outcomes without manufacturing a reference. The interpretation is constrained to the stated definition of A/B/C, 2–3 state frozen cases and short sequences. It does not identify the error of each individual arithmetic operation, validate unknown model mismatch, or establish hardware, fixed-point or universal QR advantages.

The original failure and timing definitions remain unchanged. Kernel CPU time includes failed attempts and QR covariance reconstruction, excludes the high-precision reference and rendering, and is not an end-to-end hardware performance measurement. I did not use the much more expensive exact rational reviewer oracle in a method cost comparison.

## Integrity and reproduction

[commands.json](research-b-v3-evidence/commands.json) records every new argv, UTC time, return code and raw stdout/stderr. [environment.stdout.txt](research-b-v3-evidence/environment.stdout.txt) records Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and mpmath 1.3.0; computational commands use `OPENBLAS_NUM_THREADS=1`. Old B evidence is preserved.

The required fixed-commit manifest summary succeeded. Initial and [final checks](research-b-v3-evidence/final-source-check.json) cover all 32 canonical source files including byte hashes, sizes and executable modes; no mismatch or extra production source exists. The report and linked evidence were checked for existence. The pass binds this source and does not follow later HEAD changes.
