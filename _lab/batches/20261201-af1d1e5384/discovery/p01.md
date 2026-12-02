# P01 · Crossing Drift
Category F, exploratory numerical experiment. For simulation engineers and numerical methods courses. Research question: when does endpoint state error erase cubic interpolation’s apparent gain in the timing of threshold crossings?

## Protocol frozen before coding
Oscillator q''=-q, q=sin(t+phi), v=cos(t+phi), upward crossings of q=0.35. Use 32 phases phi=2π(j+0.5)/32, steps h=1/8, 1/16, 1/32, 1/64, and eight positive-time upward crossings. Generate one trajectory from analytic endpoint states and another using velocity Verlet. For each shared bracket, compare a secant-line event estimate with bracketed bisection of the endpoint cubic Hermite polynomial using the same positions and velocities. Reference crossing times use asin and the known period. Baseline and treatment share trajectory and step grid. Report signed bias, median absolute error (MAE here means median, use full name), max absolute error and event counts. Include an RK4 control and a near-tangency missed-detection stress test separate from primary score.

**Hypothesis:** on the eighth crossing, for both h=1/16 and 1/32, the ratio of the 32-phase median absolute errors (linear / Hermite) is >=16 on exact endpoints, but in [0.5,2.0] on Verlet endpoints. Missing or mismatched crossings at any primary setting, or failure of any of the four ratios, rejects the compound hypothesis. Report actual error and realized ratios, accept negative results. The fitted slopes are descriptive only. Same cap on bisection iterations; log event estimates and analytic targets per phase. The experiment isolates interpolation and accumulated phase error; no claim to measure full vendor integrators or arbitrary dynamical systems.

## Comparator capabilities actually consulted
- SciPy solve_ivp uses event direction filtering and continuous interpolants; its RK23 uses cubic Hermite dense output. It documents the risk of several zero crossings within a step. We test simple endpoint brackets and separately audit detection losses. https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html
- SciML ContinuousCallback exposes positive/negative directions and optional interior-condition checks. This motivates a near-tangency stress test that records missed events even when a detected subset has low timing error. https://docs.sciml.ai/DiffEqDocs/stable/features/callback_functions/
- Boost.Odeint documents one-step state updates, symplectic solvers and dense output as separate interfaces. We pair two interpolants on each identical sequence of endpoint states to separate their effects. https://www.boost.org/doc/libs/latest/libs/numeric/odeint/doc/html/boost_numeric_odeint/odeint_in_detail/steppers.html
- SciPy CubicHermiteSpline takes endpoint values and first derivatives and provides polynomial root solving; useful independent cross-check where installed. https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.CubicHermiteSpline.html

## Two challenges
Orders measured only at a zero crossing can gain a spurious order by symmetry; the primary level 0.35 avoids this special case. Event matching near a grazing trajectory can silently omit or misindex a full cycle. Use independent analytic-clock windows to score missing/duplicate events and test endpoint conventions.

Alternative: compare direct and blocked overlap-add convolution under an equal working-memory restriction, measuring wall time, peak memory and analytic signal error. Inputs/audio kernels, mechanism and outputs differ from the oscillator study.
