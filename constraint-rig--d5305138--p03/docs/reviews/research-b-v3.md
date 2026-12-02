# P03 — Independent research B V3 delta review

- **Actual reviewer:** `/root/research_b`, original independent role B (implementation, fair comparison, cost and method boundaries).
- **Independence:** `implementation_participation=false`. I did not change production or read/reuse A/C oracle implementations. I sign only B.
- **Verdict:** **pass** for the stated finite-grid claims. No unresolved Important/Critical issue was reproduced.
- **Review date:** 2026-12-02 UTC; actual command times are retained.
- **Reviewed / remote commit:** `eb665a5eafc64770f460865916af62aa43357839`.
- **Project tree:** `fbfdc25305d7570330aa47ca43716e7356b80e3e`.
- **Canonical production SHA-256:** `a696207fdb06d56eb1e59d6ea351022b0bb755c42cd7a8cc1beba3d87faac189` (65 files).

## Scope and reading

This is a new review of the signed three-substep solver, internal geometry checks, explicit initialization accounting, backward physical clock, new regular/stress experiment and composed animation. The [B V1 review](research-b-v1.md) remains historical evidence for the original Cartesian constraints, projected RK4 baseline, independent reduced reference and energy/work units. Because V3 changes the shared simulation path, I reran both the complete legacy study and the new study rather than assuming that old results transfer.

I read the frozen V3 protocol, complete solver, model/chart, composition study, original study, new tests, CLI/rendering code, raw trajectories/tables, README and owner conclusions. I also read Yoshida's original paper, sections 3–4 (pp. 264–265), including the symmetry argument and equations 3.3–4.6, in the [university-hosted primary paper](https://tlakoba.w3.uvm.edu/math6737/for_final_topics/SSM_1990_Yoshida.pdf). The coefficients cancel the cubic term for a sufficiently smooth symmetric second-order map. Applying that structure to this constrained map with a physical time coordinate requires regularity and sufficiently accurate projection; the project explicitly identifies that inference and does not claim measured symplecticity.

## Visual inspection before author conclusions

I first opened the actual convergence plot and composed-motion still, decoded the production GIF, and opened a [five-frame contact sheet](research-b-v3-evidence/initial-composed-contact.png). The convergence plot visibly retains projected RK4's lower endpoint error at equal forward force counts. Axis units, assembly/drive conditions and line/marker styles are clear. The animation shows stationary pivots, changing links, endpoint trail, branch and physical timestamps. Its **90 frames / 5.4 s playback** represent a **1.4 s physical trajectory**; those durations are not conflated. See the [initial visual note](research-b-v3-evidence/visual-first.md).

I later ran simulate → replay into my own directory, decoded every regenerated frame and compared every RGB pixel and duration to production. All 90 distinct frames match; I opened the [regenerated final frame](research-b-v3-evidence/replayed-final.png) and [regenerated convergence plot](research-b-v3-evidence/composition/convergence.png). This verifies real trajectory/media reproduction, not just a filename or still image.

## Implementation and fairness

The composition is R(ah), R(bh), R(ah), with a=1/(2−2^(1/3)), b=1−2a. The implementation advances a signed physical clock after each substep, including values before zero or beyond the enclosing macrostep. Each completed internal stage checks finite state, assembly orientation and mass-weighted Cartesian rank. The final trajectory only contains completed macrosteps. A failed internal solve keeps all work consumed before failure and records the internal stage, attempted endpoint and enclosing macrostep endpoint.

RATTLE still projects along the old mass-weighted constraint normals, returns position correction to velocity and projects velocity tangentially. The RK4 comparator still uses acceleration-level constrained dynamics and projects both final position and velocity. No method gets a weaker constraint definition or a free retry. Reverse runs start at T with the terminal velocity unchanged and use negative signed increments; this also reverses the drive clock. The old autonomous velocity-flip experiment remains separate.

The new matching uses **actual forward force calls**, 120/240/480/960, giving B/2, B/4 and B/6 macrosteps for RATTLE/RK4/triple. Each success pays the declared force count; all 72 backward runs pay the corresponding count separately. Overall the regular matrix consumed **32400 forward + 32400 backward force calls**, before stress/probe/demo work. My audit recomputes these sums from the raw tables. Constraint/Jacobian/linear-solve counts remain visible. Forward initialization requires two chart solves, while reverse runs reuse the terminal state and require none. Diagnostics and initialization are not included in the unit-weight solver-operation proxy.

The per-cell elapsed measurements include forward initialization, diagnostics and Python overhead but exclude the reference, file export and plotting. This is different from both the force budget and the unit-weight operation sum. The new study does not claim wall-clock superiority. Work balance uses trapezoidal endpoint power on each method's reported macrostep mesh; it is not a fourth-order work quadrature merely because the trajectory method has fourth-order endpoint accuracy.

## Actual execution and raw-data checks

I executed the full `composition-study`: **72 regular forward/reverse pairs completed, all 9 fixed-step near-toggle attempts failed**, with every failed outcome retained. The tight observed slopes reproduce as **4.0035503, 4.0024412 and 4.0025291**. Triple improves on plain RATTLE in all 12 tight comparisons, and projected RK4 is more accurate in all 12. At loose tolerance the finest slopes reproduce as **0.2253834, 3.6169541 and 3.6001196**; the loss of order is not hidden.

All 18 non-timing composition artifacts, all 11 legacy-study artifacts and all three composed-demo artifacts reproduce byte for byte. I recomputed every order, pair ratio, resolution flag, force budget, initialization count and stage count. I reopened the six stored driven forward/backward histories, recomputed all position/velocity return norms, rod and radial constraints, kinetic-plus-gravitational energy, signed trapezoidal work and balance in SI units. Results agree within the stated floating-point tolerance. The [raw-data and media audit](research-b-v3-evidence/replay-audit.json) retains the checks.

The driven 120-call return norms are 1.25247e-13 m (RATTLE), 6.38341e-7 m (RK4), and 1.90746e-14 m (triple), using the declared 1 s factor for velocity. These are inverse-map diagnostics; they do not establish general trajectory accuracy or stability. The full old study also reproduces its rejected H1, supported autonomous H2 and all six retained stress failures. All nine supplied tests pass.

My first new-study invocation used the wrong command name `composition` and was correctly rejected with exit 2. Its original stderr is retained. I then used the documented `composition-study` and completed the whole run. This was a reviewer invocation error, not a hidden product failure.

## Independent analytic and boundary probes

### Nonlinear gravitational pendulum reference

I introduced a parallelogram with equal rotating radii l=.7 m, pivot spacing 1.4 m, unequal point masses .8 and 2.1 kg, gravity 9.81 m/s², initial angle −pi/2+.6 and zero angular speed. Both moving points share the same rotating radius, so the exact equation for phi=theta+pi/2 is `phi''=−(g/l) sin(phi)`. This is nonlinear; it is not the author's force-free constant-speed test.

For k=sin(phi0/2), nu=sqrt(g/l), and u=K(k²)−nu*t, my independent reference is `phi=2 asin(k sn(u|k²))`, `phi'=−2k nu cn(u|k²)`. I evaluated it at 90 and 130 digits, with identical binary64 endpoint exports, and directly constructed both Cartesian points and velocities. No production chart or ODE routine constructs those targets. The production reduced DOP853 reference agrees with this physical solution to **4.57e-14** in the sampled phase norm.

At force budgets 120/240/480/960 and constraint tolerance 1e-13 m, all methods complete. The finest independent endpoint slopes are **2.0000070** for RATTLE, **4.0021151** for projected RK4 and **4.0003845** for triple. At 960 calls the endpoint errors are respectively **5.03178e-7**, **1.25078e-11** and **7.80342e-10 m**. Thus the new physical test independently supports the composition's observed order while preserving the RK4 countercomparison.

### Exact finite-step map, not just exact physical motion

On a force-free regular parallelogram, the RATTLE position correction fixes the tangential displacement to l*omega*h. The regular root therefore rotates by `asin(omega*h)`, and tangent projection preserves angular speed. The composition's exact discrete phase increment is the sum of the three signed arcsines. I derived and compared this discrete map at 2, 4 and 8 macrosteps. The largest observed difference was **3.42e-15** in the combined position/velocity norm, while its physical phase error decreases from 4.52e-5 to 1.67e-7 rad. This directly checks the negative stage's cancellation and distinguishes correct finite-step dynamics from simply fitting a small trajectory error.

### Actual work instrumentation and a second-stage failure

I wrapped actual model force/Jacobian calls and `np.linalg.solve`, independently checking all three methods on a successful driven one-step input. Reported force counts equal observed calls, Jacobians equal solver plus diagnostic counts, and linear solves equal solver plus the two initialization solves. The six triple force clocks include both a negative time and a time beyond the enclosing endpoint. The sinusoidal force is evaluated at those actual clocks; no clipping or cached free force call occurs. A backward driven test returns to its initial state within 1e-10.

For a new force-free input with omega=1 and macrostep h=.65 s, `|a*omega*h|<1` but `|b*omega*h|>1`. The first stage has a real circle intersection while the second stage has no solution under the old-normal constraint correction. The real CLI returns **exit 1 / newton_limit**, failed substage 2, one completed internal stage, zero accepted macrosteps and one initial trajectory row. It records **3 consumed force calls**, 21 solver solves plus 2 initialization solves, and attempted time **−0.2282846748 s** versus macrostep endpoint .65 s. That negative attempted time is meaningful for this composed map; it is not a localized physical event time. The actual input and persisted [failure summary](research-b-v3-evidence/stage2-failure-run/summary.json) are retained.

Probe source and complete observations are [independent_composition.py](research-b-v3-evidence/independent_composition.py) and [independent-composition-results.json](research-b-v3-evidence/independent-composition-results.json). The closed-form input, finite discrete map and stage-2 counterexample were designed independently for this delta review.

## Findings, limits and integrity

**No actionable Important/Critical findings; no owner correction pending.** This implementation supports the stated finite-grid order and force-budget comparisons. Loose Newton solves can destroy the observed high order; internal stage excursions can fail even where smaller ordinary steps succeed; and sampled branch checks cannot exclude multiple crossings between sample points. All those method boundaries are visible in code, retained outputs and conclusions. Neither symplecticity, long-time stability, toggle continuation nor universal superiority is established.

[commands.json](research-b-v3-evidence/commands.json) records exact argv, UTC times, exit codes and original stdout/stderr, including both intentional failure and the corrected reviewer invocation. [environment.stdout.txt](research-b-v3-evidence/environment.stdout.txt) records the actual Python/NumPy/SciPy/mpmath/Pillow versions. Old B evidence is untouched.

The explicit fixed-commit manifest command and initial/final complete source checks succeeded. [Final source check](research-b-v3-evidence/final-source-check.json) covers all 65 canonical production files, with matching bytes, sizes, executable modes and no extra source file. All report evidence links exist. This verdict binds the fixed commit and canonical bytes above, not an unverified later revision.
