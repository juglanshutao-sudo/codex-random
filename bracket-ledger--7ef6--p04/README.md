# 夹逼求根账 · Bracket Ledger

How many black-box calls buy a *certified interval* around a scalar root? On the 27 translated and scaled crossings in this study, safeguarded interpolation used a median of **22 calls**, compared with **30** for bisection. All 54 runs reached the same full-width threshold. On the nearly flat seventh-power challenge, bisection took 30 calls and the hybrid took 54. The study counts function evaluations, including failed evaluations and endpoint checks.

## Reproduce or use it

Run these commands in this directory with Python 3.12 (tested on 3.12.14). The solver, cases, CLI and study use only the standard library.

```sh
python cli.py list
python cli.py solve quadratic_-3_1 --method hybrid --budget 128 --tolerance 1e-8
python cli.py solve flat_seventh --method secant --budget 8
python experiment.py --output /tmp/bracket-ledger-study
python verify.py
```

The first solve finds the positive quadratic-branch crossing at −3 + √2. The second solve intentionally exits with status 1 and prints its surviving enclosure. To choose a different interval, add `--bracket LO HI`. Use `python cli.py solve --help` for flags. The program returns exit code 0 when the requested width is met or a zero is found, 1 for other solver outcomes and 2 for invalid CLI arguments.

For your own deterministic, real-valued callback, import the solver directly. The result is a dictionary suitable for JSON export.

```python
from ledger import solve
r = solve(lambda x: x*x-2, 1, 2, method="hybrid", budget=40, tolerance=1e-8)
print(r["status"], r["certificate"], r["calls"])
```

Inspect the last certificate and the per-call `trace`. Every row records the proposal type, x, returned function value and the enclosure available **after that call**. The first endpoint alone establishes an enclosure only if it is a zero. The midpoint is a binary64 point and the outward-rounded radius bounds its distance to any root in the interval. When an interval is too wide to encode its full width in binary64, its displayed width is null and its endpoints still identify it exactly. [Worked JSON ledger](evidence/demo.json)

## Solver and stopping rule

A continuous function with opposite endpoint signs has at least one zero in its interval. A new interior sample can replace the endpoint with the same sign. For multiple roots, the certificate means that *some* root lies inside. Meaningful certification assumes reliable signs and that a returned zero is a mathematical zero. Callback underflow, cancellation, discontinuity and measurement noise can invalidate this model. The package does not validate continuity.

Bisection always evaluates the rounded midpoint. The hybrid proposes the secant through the current signed endpoints. An exterior or rounded-to-endpoint proposal falls back to the midpoint. If a sample leaves more than three quarters of the previous width, the next step is a midpoint. Pure secant uses its last two samples and can extrapolate. An observer tightens its initial sign bracket using interior samples, allowing all three methods to use the same success condition. The observer never changes a pure-secant proposal. An exterior zero cannot certify the tracked crossing.

The success conditions are a returned zero inside the tracked interval (`exact`) or an exact endpoint difference at most the requested absolute tolerance (`width`). Other outcomes are `budget`, `same_sign`, `adjacent_floats`, `stalled`, `undefined_secant`, `outside_zero` and `evaluation_error`. A valid bracket may still be wider than requested when the call cap is reached. Radius accounts for midpoint rounding even between adjacent floats. Fraction arithmetic evaluates proposal geometry and width comparisons on the exact binary64 inputs. This implementation prioritizes traceability, with higher arithmetic overhead than a compiled library solver. Each new callback invocation is charged once. A repeated proposal identified before invocation costs zero.

## Experiment and findings

The frozen plan specifies families, grid, challenges, scoring and falsification rules. It fixes a 128-call cap and 1e−8 absolute full-width threshold. The independently computed reference roots use 100-digit Decimal arithmetic. Polynomial signs come from exact rational evaluation followed by binary64 conversion. The exponential workload evaluates with 90-digit Decimal before binary64 conversion. Every logged enclosure, radius, sign witness and counter was checked. The numerical reference is a high-precision check, not a formal proof of transcendental root location. [Protocol](PROTOCOL.md)

| Primary family (9 cases each) | Bisection median | Hybrid median | Pure secant median | Pure secant successes |
| --- | ---: | ---: | ---: | ---: |
| Affine | 29 | 29 | 128 | 0/9 |
| Positive quadratic branch | 30 | 21 | 10 | 5/9 |
| Exponential | 30 | 22 | 10 | 7/9 |
| All 27 | 30 | 22 | 128 | 12/27 |

The table uses the declared score of 128 for missing certificates, even if the method stops early. Pure secant actually used at most 10 calls on the primary suite. It stalled on 15 primary cases, often very near the true root with an opposite-sign sample still too far away. The CSV distinguishes the last evaluated point's error from the certified midpoint's error and the enclosing radius. [Raw per-run data](evidence/runs.csv)

The primary median saving was **26.7%** against the 10% threshold. The hybrid and bisection certified all 27 primary cases. The maximum primary costs were 40 for hybrid and 37 for bisection. The hybrid used 40 calls for the unit-scale exponential shifted by 1/8. On the flat challenge pure secant spent all 128 evaluations without reaching width. Each method recognized the left endpoint, right endpoint and exact interior challenge after 1, 2 and 3 calls respectively. In total, 93 runs made 1,920 calls with zero invalid enclosures in the recorded traces. These deterministic synthetic cases do not establish an average saving for arbitrary inputs or a wall-time speedup. [Summary](evidence/summary.json) · [All call traces, gzipped JSON Lines](evidence/traces.jsonl.gz)

## Reference points and scope

Consulted the installed SciPy 1.17.0 API documentation on 2026-12-01, using the docstrings of the three public functions below. The linked manuals provide the corresponding API descriptions. The comparison concerns interfaces and mechanisms. Numerical baselines in this experiment are the local classical bisection and pure secant implementations. The workloads, scripts and ledgers were created for this project. No SciPy code or third-party datasets were incorporated. SciPy is distributed under BSD-3-Clause with additional notices for bundled components.

| Reference | Capability observed | What this project measures differently |
| --- | --- | --- |
| [SciPy bisect](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.bisect.html) | Requires opposite signs on a continuous interval and documents combined absolute/relative root accuracy. | Logs both endpoint witnesses and enforces absolute full interval width after each call. |
| [SciPy brentq](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.brentq.html) | Combines bracketing, bisection and inverse quadratic interpolation. | Uses a simpler endpoint-secant proposal and publishes its worst observed cost. This study did not benchmark Brent's method. |
| [SciPy newton](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.newton.html) | With no derivative the routine uses the secant method. Its documentation cautions that a small step alone cannot guarantee a root. | Passively tracks the initial crossing to evaluate pure secant under the same certificate requirement. |

## Development record

- **V0, 2026-12-01.** Probed exact endpoint accounting, quadratic convergence and flat-root stagnation. Run `python probe.py`. All six runs contained the reference root, while the flat example falsified a universal speedup. The probe had no open-secant baseline or budget-wide evaluation. [V0 output](evidence/v0.json)
- **V1, 2026-12-01.** Added the reproducible full study, exact binary64 geometry, pure-secant observer, importable solver, CLI and regression checks. Run `python verify.py` to replay the cases and compare saved artifacts, including all decompressed traces. Comparisons use identical call budgets and stopping conditions. Remaining questions include signs from noisy callbacks, performance on other root geometries and real wall time.


## Independent review, V2 and V3

Three reviewers reproduced the original study. Their source material is in [reviews](reviews/). V2 repairs the callback-failure path reported independently by the method and counterexample reviewers. A RuntimeError on the third call now records that call, the exception type and the last valid enclosure. KeyboardInterrupt continues to propagate. The regression suite reproduces both outcomes.

V3 runs a separate post-review sensitivity study. The exact roots are nine distinct fractions over 19 inside [0,1]. The function is the signed odd power of the exact rational difference, rounded once for its return. Five multiplicities cross three full-width tolerances (1e-4, 1e-8, 1e-12), giving 135 paired cases. Every reported bracket was checked against its independently known root. Reproduce with `python stress.py`. Median paired savings in calls (bisection minus hybrid) by multiplicity were **1 → -1, 3 → -22, 5 → -23, 7 → -23, 9 → -23**. This follow-up shows how strongly root shape changes the economics of interpolation. The original threshold remains supported within its declared cohort. [Paired results](evidence/sensitivity.csv)
