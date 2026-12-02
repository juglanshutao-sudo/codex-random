# V3 results and limitations — actual current execution

Version 1.1.1, /root/p08. This is an author execution report, not independent approval. Full reproduction ran **2026-12-02 15:08:08–15:09:15 UTC**, Python3.12.16, NumPy2.3.5, SciPy1.17.0, Matplotlib3.10.8. Raw records: `../evidence/reproduce.json`; study records: `../evidence/study.json` and `.csv`. Every subprocess's command, stdout/stderr and expected/actual exit is preserved.

## Validation delivered

- 55 actual unittest passes: unchanged26 V1 checks,21 V3 checks and8 numerical/rendering repair regressions.
- 9 V1 CLI workflows, with newly written regression outputs under `v3/evidence/v1-regression/`; complete original/reopened reports equal.
- 13 V3 CLI workflows, including actual geometry/normal/friction/cap edit, save/reopen, adaptive export, two replay entrances, segment/point/empty, explicit budget exhaustion and rejection of a wrong design or rehashed malicious certificate.
- Real local wheel build/install; 5 installed-copy operations. Installed standalone replay asserts that NumPy/SciPy/Matplotlib were not imported even after the audit.
- Four current PNGs actually opened; paired SVGs suitable for print. See visual-check.md. No browser/hardware claims.

The red/green records are genuine. Initial V3 tests failed because the module was absent; workflow tests failed because geometry editing/refine did not exist. A deliberately injected LP RuntimeError initially escaped; the targeted exact-fallback correction was made and tested. The injection is a robustness test, not an observed real solver crash. Separate actual bad-scaling evidence is below.

## Repair recheck

The original tiny-cap timeout was reproduced before repair and removed by an exact integer root construction. Default rendering also retains the nonzero bound with explicit scaled units. The original3 no-render probes,2 default-render probes and installed1e-300 input all succeed with the expected budget-exhausted exit3; these are not feasibility-success claims. Full details: [ops-v3-001.md](ops-v3-001.md). The34 top-level commands and separate3-probe log are current. Comparing all36 rows with the archived1.1.0 study changes only `seconds` and `replay_seconds`; every non-timing field is identical.

## Frozen equal-budget study

Eight fixed synthetic cases; five 2D cases use budgets8/16/32, segment/point/empty use8. There are18 pairs /36 rows. Baseline is the unchanged V1 `force_domain` path. Both methods have the same maximum LP-query budget; V3 can stop earlier and actual calls are instrumented. The independent oracle imports no production module and enumerates all product-triangle vertices/edges for each small design. It verifies `inner ⊆ exact slice ⊆ outer` using rational geometry. The oracle never participates in production termination.

| Case / budget | V1 actual missing distance N | V3 actual missing distance N | V3 proven upper N | V3 query count / outcome |
|---|---:|---:|---:|---|
| Opposed jaws, Tz0 /8 | 0 | 0 | 0 | 8 /target met |
| Opposed jaws, Tz0.8 /8 | 15.540574 | 0 | 4.525483 | 8 /budget exhausted |
| Opposed jaws, Tz0.8 /16 | 0 | 0 | 0 | 10 /target met |
| Orthogonal rectangle /8 | 0 | 0 | 0 | 5 /target met |
| Four contacts /8 | 32.061000 | 6.255398 | 25.346879 | 8 /budget exhausted |
| Four contacts /16 | 6.022432 | 1.305249 | 2.741276 | 16 /budget exhausted |
| Four contacts /32 | 4.89e−11 | 0 | 0 | 22 /target met |
| Thin rotated /8 | 1.2 | 0 | 1.087126 | 8 /budget exhausted |
| Thin rotated /16 | 1.2 | 0 | 1.35e−15 | 10 /target met |
| Diagonal segment /8 | 0 | 0 | 0 | 6 /target met |
| Disabled point /8 | 0 | 0 | 0 | 0 /target met |
| Outside moment /8 | empty | empty | not applicable | 0 /empty |

The thin rotated true area is96 N²; V1's sampled convex hull misses the two narrow extreme directions and has zero area at all three tested budgets. This is not interpreted as an infeasible true slice. The two nonzero-distance budget-exhausted cases with an already complete inner set demonstrate that an accurate answer and a proven approximation tolerance are distinct.

The four-contact exact model area is40884.188558288195 N² as a displayed float. V1 rounds plotted hull coordinates to10 decimals, so its32-direction polygon has a signed area difference of −5.37e−9 N² and a tiny outside-oracle distance. We keep that negative signed error instead of clamping it to zero. V1's numerical feasibility tolerances do not provide a strict rational inner-set statement.

## Cost and negative findings

In this measured run, four-contact construction times for budgets8/16/32 were approximately **15.5/36.5/105.3 ms** for V1 and **66.2/314.5/283.3 ms** for V3. V3 independent replay added **27.0/168.4/259.3 ms**, respectively. Exact certificates cost computation; they are not advertised as a universal speedup. Symmetric easy cases obtain no accuracy improvement, although early stopping can save queries at larger caps.

Timing is one pass on one host, baseline first for each pair, without randomized ordering or confidence intervals. The retained records support observed cost accounting, not a general performance ranking. No case was removed after seeing a loss or unmet target.

## Actual ill-scaling falsification

`bad-scaling-design.json` uses opposed arms1e−12 m, mu1e−10, caps1e12 N and Tz7e−11 N·m. All ten numeric queries returned HiGHS status0. For direction approximately `(2e−10,1)`, the raw candidate support is−210 N while the exactly reconstructed support is270 N: a difference of480.00000000000006 N. The raw moment residual is about−3.96e−27 N·m and triangle violation is zero; its small residual alone does not establish support optimality.

The exact reconstruction checks4 scalar dual candidates for that direction. The final slice uses10 queries, has zero inner/outer gap, and passes independent replay. Raw candidates, residuals, multipliers and exact witnesses are all retained. This is the substantive reason the V3 bound does not trust optimal flags or merely inspect primal residuals.

## Claim boundary

Strict statements concern the exact rational interpretation of stored binary64 generator data, not ideal unit normals, uncertain materials or hardware. The supplied support witnesses prove optimality for the single-moment support subproblem. They do not upgrade V1's total-normal, alpha or rho optima to independently certified upper bounds. Scalar breakpoint enumeration can be quadratic in contact count and exact rational arithmetic can become expensive; support budget is capped128, contact count64, checker file size30 MB. The small independent oracle is exponential and capped5 active contacts.

Checksums bind content and design for replay; they are not signatures or authentication of authorship/timing. Final independent review must bind root's current immutable source and actually rerun its own counterexamples. The previous initial review's lost raw files are not recreated as if they still existed.
