# P03 · Independent research review C · V3

**Verdict: pass.** Reviewer `/root/research_c`, actual role C, with no implementation or A/B review participation. New execution evidence only; no lost prior logs are credited.

## Binding, read scope and visual inspection

Commit `c6c979e93db1efc8bfb81243f4e0ec0553d956bc`; project tree `bcf44980d342085206d1e64b2dd169108e5af314`; canonical SHA256 `a696207fdb06d56eb1e59d6ea351022b0bb755c42cd7a8cc1beba3d87faac189`. All **65** bound files matched before and after. Only this C review subtree was written.

Read shared review instructions, project brief, README, model design, frozen V1/V3 protocols and production model, solver, chart, study and composition code. Opened the actual convergence plot before source inspection; it shows RK4's advantage explicitly. A new example simulation and GIF replay were executed. I decoded all **90** GIF frames and opened actual frames 0/30/60/89, showing physical times 0/0.470/0.940/1.400 s. Fixed pivots/metric axes stay fixed and the moving linkage/trail visibly change. This is static inspection of decoded frames, not a claim of real-time playback. The 1.4 s demonstration is separate from the 0.4 s study.

## Complete reproduction and independent work

`rerun.py` executed the tests, complete V1 matrix (**36 fixed + 12 matched + 6 stress**), complete V3 matrix (**72 forward/reverse pairs + 9 stress**), driven triple CLI example and replay. All five commands exited 0. The **27 deterministic numeric files** match committed bytes; wall timings are deliberately excluded.

`independent.py` re-executes all 72 V3 forward/reverse pairs and all 9 stress attempts. It stores raw t/q/v arrays in `raw-trajectories.npz` and independently recomputes lengths, radial velocities, energy, trapezoidal drive work, endpoint errors, mirrored phase errors and convergence slopes. It wraps actual force, Jacobian, rod and NumPy linear-solve calls, including initialization, diagnostics and failed attempts. All observed counters reconcile with reported subdivisions. The arbitrary unit-weight cost proxy is not described as total wall runtime.

My physical oracle uses a separately written scalar trigonometric rocker-closure solution and implicit scalar derivatives. Effective inertia and potential derivative give the Lagrange angular equation, integrated with **Radau**, without importing the author's circle-intersection chart or DOP853 oracle. All three forcing/assembly cases receive a tighter-tolerance check. Maximum endpoint refinement difference is **3.81e−15 m**; the largest difference between independently and author-referenced endpoint error values is **7.66e−13 m**. These are observed agreements, not certified absolute error bounds.

## Results and falsification

**C-P03-001 — finite projection tolerance limits order.** The tight-tolerance finest composition orders from the independent physical reference are **4.00064, 4.00243, 4.00252**, within the prescribed [3.5,4.5]. The loose-tolerance negative branch is **0.22550**. The formal cancellation of cubic local error does not remove this measured loss of order. The author's slightly different tight slope numbers are consistent with the sub-picometre reference endpoint difference at very small errors; I retain my independently obtained numbers.

**C-P03-002 — true signed time and attempted work.** For the driven 120-call run, actual force evaluation times span **−0.00702414 to 0.40702414 s**, with the same extent on the reverse leg. Reverse trajectories start from unchanged terminal velocities and descending physical timestamps, ending at 0; this is genuinely the inverse time map. All nine near-toggle cases fail, and accepted prefixes plus work from failed attempts remain. A separate forced Newton failure has only the initial recorded state, zero completed stages, one actual force evaluation, failed stage 1 and an attempted time beyond its macro endpoint. Nothing is silently counted as an accepted step.

For an additional force-free parallelogram, I derived the discrete RATTLE angle advance **asin(hω)** and the three-stage sum with signed h, separately from the continuous physical rotation θ=θ0+ωt. At 10/20/40 steps, simulated state arrays agree with this analytic discrete map to **3.65e−14** maximum component error. This is an independent geometry/algorithm control, in addition to the general physical oracle; no production reference routine supplies its expected coordinates.

**C-P03-003 — accuracy comparison remains qualified.** At the 12 matched tight force budgets, composition improves on ordinary RATTLE in **12/12**, and projected RK4 improves on composition in **12/12**. Higher composition order does not establish it as the most accurate method at equal actual force counts. Counts for Jacobians, constraints and solves are also retained; the force-only budget and unit-weight proxy answer different cost questions.

**C-P03-004 — frozen V1 rejection retained.** Independent aggregation from freshly regenerated V1 rows rejects H1: both 40-step assemblies have constraint residual ratio exactly 1 instead of ≥1000. Four other pairs pass, insufficient for the frozen conjunction. H2's median phase return norm is **5.6223e−14 m** for RATTLE and **1.1311e−6 m** for RK4 under the V1 autonomous velocity-flip experiment; that historical test is kept distinct from V3's signed-clock reverse.

## Evidence and practical limits

Exact commands/exit codes: `commands.json`. Raw compressed trajectories SHA256 **38e5a10a3e4ed03d95f22d0729441f2082d78539415071a514e2b174078ac72b**; field order is stored in `independent-summary.json`. Full cost/time calls, recomputed diagnostics and mirrored returns are in `regular-audit.json`; all failed attempts are in `stress-audit.json`; independent oracle parameters and evaluation counts in `oracle.json`; exact-motion/failure controls in `analytic-and-failure-controls.json`; replay observations and hashes in `visual-observations.md` and `replay-decode.json`.

No unresolved corrective findings remain in the frozen scope. Constraint/branch checks sample discrete endpoints and cannot rule out two crossings between them. The point-mass idealization omits link inertia, friction, impacts and hardware effects. Wall measurements are not a performance superiority test. The reference is numerically refined, not interval certified. These limitations are preserved in the delivery rather than replaced by formal-order or reversibility claims.

## Remote source-equivalent mapping and final audit

The parent root's committed-production integrity record identifies remote commit `eb665a5eafc64770f460865916af62aa43357839` and remote project tree `fbfdc25305d7570330aa47ca43716e7356b80e3e`. I actually read that record and matched its canonical hash and 65-file count to my immutable local review binding. This is canonical production-source equivalence, not an assertion that every excluded bookkeeping/review byte or project tree is identical. It does not alter the original reviewed commit/tree. I did not independently fetch the remote object in this C review or claim that these C review files themselves were already pushed.

The final `complete-binding-audit.py` re-read the immutable Git manifest and checked **every current production file byte, size and executable mode**, recomputed the canonical hash, and checked for unexpected non-review production files (ignoring generated Python caches). All four projects match. Exact per-file results and the root-record hash are saved in `research-c-v3-evidence/end-of-review-source-check.json` and `remote-source-equivalence.json`.
