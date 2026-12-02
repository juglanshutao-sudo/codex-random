# P08 V3 owner handoff — 1.1.1

Project `20261202-d5305138-P08`, category **C**, owner `/root/p08`, directory `wrench-fixture--d5305138--p08/`. Status remains **implemented_pending_review**. This is the same project and original owner, following explicit V3 authorization. No Git mutations, shared registry edits, subagents, browser or hardware claims were made.

## Outcome and what materially changed

V3 now constructs actual adaptive inner/outer force polygons for a prescribed external moment, with a saved approximation bound that a separate checker can replay. It adds exact support witnesses, rational polygon geometry, a meaningful absolute-distance target, explicit budget exhaustion, geometry/normal editing, saved reports and printable output. It is not a sampling-count increase or a documentation-only iteration.

The selected mathematics exploits this model's single moment equality. HiGHS supplies a candidate moment multiplier; exact contact-triangle breakpoint search reconstructs a feasible contact allocation whose support value equals an independently evaluated upper bound. The guarantee is exact for the **saved rational generator model**. It is not an unconditional guarantee about ideal unit normals, uncertain real geometry or hardware. That model distinction is present in design, certificates, README and figures.

### Files and boundaries

| Component | Files |
|---|---|
| Frozen decisions, risk/proof/acceptance matrix | `v3/docs/design.md`, `v3/docs/plan.md` |
| Exact candidate reconstruction and adaptive enclosure | `wrench_fixture/certified.py` |
| Independent standard-library checker | `wrench_fixture/replay.py` |
| Real geometry edit / refine / replay workflow | `wrench_fixture/model.py`, `cli.py` |
| Printable folio and study plot | `wrench_fixture/adaptive_render.py`, `v3/make_figures.py` |
| Independent exponential small-case truth | `v3/oracle.py` — no production imports or LP |
| Frozen comparison and full reproducibility | `v3/study.py`, `v3/reproduce.py` |
| New tests | `tests/test_adaptive.py` —21 V3 tests; `tests/test_rounding.py` —8 repair regressions; original26 retained |
| Reading / results / visual observations | `v3/docs/references.md`, `results.md`, `visual-check.md` |
| Stable binding without mutable metadata cycles | `v3/manifests.py`, `source-manifest.json`, `artifact-manifest.json` |

`analyze` retains V1 fixed-angle behavior, alpha/rho and separation evidence for compatibility and fair comparison. Original `demo/` and historical `evidence/` products are preserved; new V1 regressions go under `v3/evidence/v1-regression/`. The old owner report is retained at `v3/docs/v1-owner-snapshot.md` with explicit historical status.

## Independent finding P08-OPS-V3-001 — author repair, closure pending

The original reviewer found an accepted-input hang: one origin contact with mu0 and cap1e-200/1e-300, budget1 and tolerance0. The author reproduced both 4-second timeouts before changing production code. The cap1e-100 control returned exit3. Evidence is preserved under `v3/evidence/ops-v3-001/red-*`; prior1.1.0 author execution records were archived in `prior-v1.1.0/`.

Version1.1.1 replaces `sqrt(float(exact_squared_gap))` plus a linear nextafter walk with integer binade selection, exact rational scaling, `isqrt`, one ceiling comparison and exact `ldexp`. The result is the smallest finite binary64 upper square root. Zero, subnormals, min-normal, adjacent-float interiors, finite roots with overflowing squares, max-finite and nonfinite arguments are covered. A value with no finite binary64 upper bound raises explicitly; no accepted-contact minimum was added. The existing independent replayer is byte unchanged and still checks the returned and preceding floats through exact rational squares. The proof is in `v3/docs/ops-v3-001.md`.

The reviewer also pointed to the renderer's analogous conversion. The author actually reproduced a zero history curve while the repaired certificate said1e-200 N. The renderer now uses the tight upward bound and explicit axis-unit scaling. Two default-render paths, at1e-200 and the smallest positive binary64, keep their nonzero bounds and visible outer segments while displaying BUDGET EXHAUSTED. Both final PNGs were actually reopened after complete reproduction.

Fresh original probes all return exit3 in0.745–0.832 s, preserve exact gap=cap² and display=cap, and pass independent replay. The8 new tests include600 adjacent-float interior values and actual default-figure artist/pixel checks. Full55 tests, all original workflows and36 study rows were rerun. Only the two timing fields changed across study rows; areas, error values, statuses and call counts are unchanged (`study-regression.json`). Installed-copy checks include the original1e-300 trigger and standard-library replay.

The34 top-level command records include a probe script whose3 bounded CLI subprocesses are separately logged. There are also2 default-render trigger commands and5 installed-copy checks. `P08-OPS-V3-001` remains pending the original reviewer's actual verification; the author does not close an Important finding.

## Fresh execution evidence

Complete current reproduction: **2026-12-02 15:08:08.151882–15:09:15.989864 UTC**.

Environment: Python3.12.16, NumPy2.3.5, SciPy1.17.0, Matplotlib3.10.8.

```bash
python -m unittest discover -s tests -v
python v3/reproduce.py
python v3/manifests.py
```

| Actual check | Result / raw evidence |
|---|---|
| Full unittest suite | **55 passed** = unchanged26 V1 +21 V3 +8 numerical/render regressions; `v3/evidence/tests.txt` |
| Original CLI regression | **9 workflows**, actual all exit0; complete original/reopened report equality |
| New CLI | **13 workflows**, expected success, budget exit3, binding/tamper exit4, invalid-input exit2 |
| Process accounting | **34 recorded top-level subprocesses**, every actual exit equals its expected exit; `v3/evidence/reproduce.json` |
| Independent small-case study | **18 pairs /36 rows** over frozen8 cases; exact containment checked against independent product-edge oracle |
| Package installation | Actual wheel build/install to `out/v3-package-check/`; **5 installed-copy operations** including refine and standalone replay |
| Standard-library replay | Fresh subprocess blocks all NumPy/SciPy/Matplotlib imports during audit; installed-copy audit also verifies no numeric library was loaded |
| Visuals | Six final PNGs actually opened after the current reproduction; notes in `v3/docs/visual-check.md` |
| Manifest independence | Real mutations in an isolated copy; mutable metadata leaves source digest unchanged, production mutation changes it; `v3/evidence/manifest-independence.json` |

The main reproduction log contains exact arguments, cwd, stdout/stderr and expected/actual return codes. Build/install used the already installed dependencies with `--no-deps --no-build-isolation`; it does not claim dependency installation on a clean disconnected machine. Source code contains no absolute workspace-path dependency.

### Real user workflow executed

```bash
python -m wrench_fixture edit examples/bench_fixture.json --out v3/examples/edited_fixture.json --name "Offset jaw / revised capacity" --position-m left_jaw=-0.065,0.004 --normal left_jaw=1,0.08 --mu right_jaw=0.32 --cap support_A=105
python -m wrench_fixture refine v3/examples/edited_fixture.json --case drilling --out v3/demo/edited --budget 32 --tolerance 0.05
python -m wrench_fixture replay v3/demo/edited/design.resolved.json v3/demo/edited/certificate.json --out v3/demo/edited/replay-command.json
python -m wrench_fixture.replay v3/demo/edited/design.resolved.json v3/demo/edited/certificate.json --out v3/demo/edited/replay-standalone.json
```

The edit is real: position, normal, friction and cap all change, save and reopen. The resulting canonical design SHA-256 is `517583008ddc2944feec9a94a06e5cd66eb2dbf6f5e2a0594dd6a80538f4c1b3`. It reaches identical inner/outer polygons in **24/32 queries**, then passes both saved-file replay entrances. SVG and PNG are in that directory, with exact samples and history CSVs.

## Numerical result and proof boundary

Each rational support witness contains a direction u, exact contact coefficients, a moment multiplier q, the support value, exact active-face interval, actual LP status/iterations/raw candidate/residuals and the number of exact candidates examined. The checker independently reconstructs contact forces and moment, nonnegative/cap constraints, and the upper formula

`U(q) = q b + Σᵢ maxⱼ(−u·fᵢⱼ − q mᵢⱼ)`.

Primal support equality with U(q) proves optimal support for the represented model. Producer code uses clipping/monotone hulls; checker code uses boundary intersections/gift wrapping and replays **every history step**. It checks the final area interval and exact squared distance bound, design SHA, displayed coordinates and upward-rounded displayed distance. It performs zero LP solves and imports neither production support nor solver code.

A checksum is not authentication. Rehashed adversarial records with altered allocation, support, outer polygon, history, counts, LP residual, target or moment are rejected through the arithmetic checks. Changing input geometry/capacity rejects the old report binding. A `passed` audit of a budget-exhausted report certifies its coarse enclosure; it does not flip `target_met` to true.

The distance certificate covers Euclidean Fx/Fy distance at fixed Tz. It does not combine mixed N/N·m units into one unexplained norm. An origin shift alone shears the fixed-moment condition by the external force; tests use the appropriate moment transformation instead of asserting that unchanged numeric Tz is invariant.

## Independent comparison, including adverse outcomes

The frozen matrix is in `v3/docs/design.md`. Complete reference sets come from product-triangle vertices/edges, at most5 active contacts, with no production imports. The source code does not consult this oracle to choose query directions or stop. Budgets are equal caps, not fictitious equal actual call counts.

| Fixed case / budget | V1 worst omitted distance N | V3 worst omitted distance N | V3 proven upper N | Outcome |
|---|---:|---:|---:|---|
| Four contacts /8 | 32.061000 | 6.255398 | 25.346879 | budget exhausted |
| Four contacts /16 | 6.022432 | 1.305249 | 2.741276 | budget exhausted |
| Four contacts /32 | 4.89e−11 | 0 | 0 | target met in22 calls |
| Thin rotated /16 | 1.2 | 0 | 1.35e−15 | target met in10 calls |
| Opposed jaws Tz0.8 /8 | 15.540574 | 0 | 4.525483 | budget exhausted |

The last row has a complete inner set according to the independent oracle, but the production outer evidence is still loose. V3 correctly refuses to claim the requested0.05 N target. The thin rotated fixture has a similar negative result at8 queries. Easy symmetric cases show no accuracy improvement.

The exact work costs time: four-contact construction at budgets8/16/32 measured approximately **66.2/314.5/283.3 ms** for V3 versus **15.5/36.5/105.3 ms** for V1; independent replay adds27.0/168.4/259.3 ms. These are one-run observations, baseline first, not a statistically established speed ranking. The original rounded baseline also has a retained small negative signed area error at32 directions; it is not silently clamped to zero. Details and all rows: `v3/docs/results.md`, `v3/evidence/study.csv`.

### Actual ill-scaling counterexample

`v3/evidence/bad-scaling-design.json`: 1e−12 m opposed arms, caps1e12 N, mu1e−10 and Tz7e−11 N·m. All numeric queries return status0. At direction approximately `(2e−10,1)`, raw support is−210 N and exact support270 N, a **480.00000000000006 N** difference. Raw moment residual is about−3.96e−27 N·m and triangle violation0. Small residual plus optimal status is insufficient for support optimality here.

V3 examines4 exact dual candidates for that direction and finishes the complete slice in10 support calls with zero inner/outer gap. The saved witness passes independent replay. This is current real data, separate from the explicitly labeled RuntimeError-injection test. The original V1 lever-overload separation certificate and full-box failure examples remain in the original and current regression outputs.

## References and demand

The original three primary sources were actually reopened during V3: Modern Robotics Force Closure transcript; Drake StaticFrictionConeConstraint class/formula; complete short GraspIt! Grasp Quality chapter. New primary reading: Boyd/Vandenberghe revised lecture slides on support hyperplanes, Lagrangian lower bounds and duality; Python3.12 Fraction exact-float construction; SciPy HiGHS equality marginals/status/residual documentation. Exact URLs and read portions are recorded in `v3/docs/references.md`.

The inaccessible textbook PDF was not falsely labeled read; the accessible original-author slide PDF was used. These sources establish the underlying teaching/engineering workflow, not a fabricated market survey. No external source code or image was copied. The project implements established convex methods and claims no algorithmic novelty.

## Stable manifests and recovery truth

New manifest source inputs exclude `project.json`, README/status/owner/iteration reports, independent reviews, runtime command logs and manifest files themselves. Artifact binding lists fixed mathematical/visual outputs and excludes those mutable records too. `v3/evidence/manifest-independence.json` proves this using actual metadata writes and an actual production-code mutation in a temporary copy. The generated local source digest is in `v3/source-manifest.json`; root's Git commit/tree and canonical source digest remain the authoritative independent-review binding.

Old `evidence/source-manifest.json` and `delivery-manifest.json` are explicitly historical V1 author snapshots; their bytes were preserved. Their now-stale metadata hashes are not presented as a current source claim. Full final file bytes, including mutable records, are bound by Git tree rather than a self-referential delivery list.

Root reported that the earlier real initial review ran extensive checks, but its unpushed raw report/logs were lost in the second filesystem replacement. This project does not fabricate those lost files or count them as final approval. The old owner snapshot is preserved as history; all V3 claims above come from current source and freshly executed evidence.

## Remaining limits and final review handoff

- Exact bounds concern the saved rational generator model, excluding float normalization, uncertain inputs and hardware. The norm-squared deviation disclosure is not a physical error interval.
- The new certificates prove support-subproblem optima and polygon enclosures. V1 minimum-normal, alpha/rho optimal upper bounds still depend on HiGHS status.
- Fixed contacts, one rigid planar body, static Coulomb model; no elastic preload, shared actuators, contact formation, stress/pressure or dynamics.
- Exact fallback can cost quadratic work in contact count; rational arithmetic and independent replay add overhead. Input budget/contact/file limits are documented. The small truth oracle is exponential and deliberately capped.
- Six current render examples were visually inspected; no all-platform/font/extreme-density visual guarantee. No browser/hardware checks.
- Checksums cannot authenticate who ran a program or its timing; raw execution records remain author evidence until independent reproduction.

Version1.1.1 is author-frozen for root to pin and return to **the original review_ops** to verify P08-OPS-V3-001 and the final review. The owner does not self-approve or invent V2/final-review completion. The strongest reviewer attacks are rehashed malformed certificates, degenerate/near-empty sets, edited design bindings, the bad-scaling input, and the distinction between a valid coarse enclosure and meeting the requested target.
