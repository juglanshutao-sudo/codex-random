# Impact Almanac

**Batch 20261201-e903cee0 · P02 · registered-study proposal**

A bouncing-ball simulation can apply the coefficient of restitution exactly at every collision yet still put energy into the trajectory by snapping a late impact back onto the floor. When does this produce measurable timing and energy error, and what happens when infinitely many bounces accumulate in finite time? This lab gives simulation authors an auditable comparison under a single rigid point-mass model.

Release from rest at height h, mass 1 kg, gravity g, flat immovable floor, no drag, constant restitution e in [0,1]. Compare (a) ballistic event localization, velocity reset and analytic completion of an unresolved geometric tail against (b) fixed steps with exact free flight, detection at a downward penetrated endpoint, projection to the floor, and the same velocity reset. The latter is an intentionally specific baseline commonly used in simple simulations. Full complementarity solvers use additional machinery. The accuracy reference is an independent high-precision geometric-series oracle. Deliver a CLI, raw aligned event records, terminal-rest audit, scale-normalized parameter sweep and repeatable tests.

## Three inspected references

- The Simulink bouncing-ball example derives the finite accumulation time and shows the chattering that may persist after it. Adopt the accumulation time as a separate observable and quantify energy after it. [MathWorks, Simulation of Bouncing Ball](https://www.mathworks.com/help/simulink/slref/simulation-of-a-bouncing-ball.html)
- Siconos separates smooth evolution from unilateral impact equations and describes a root-located event-driven integrator. Use ballistic flight plus a local root here, then perform the restitution reset explicitly. Our endpoint baseline is a projection algorithm, and claims apply only to that algorithm. [Siconos, Event-Driven Schemes](https://siconos.readthedocs.io/en/latest/Docs/sphinx/users_guide/event_driven.html)
- SciPy describes zero localization and the possibility of missed crossings within a solver step. An event count alone cannot establish time accuracy. Pair the nth detected impact with its independently predicted time and kinetic energy. [SciPy, solve_ivp events](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html)

These are documentation and reference-model comparisons. None of the three external solvers has been benchmarked here. The contribution is a reproducible error audit of a particular discretization, with aligned-grid controls and explicitly labeled terminal behavior.

## Limited probe

For h=1, g=2, e=0.8, the first drop takes 1 s. Geometric summation predicts a limiting time of 9 s and a third rebound energy of 0.262144 times release energy. Command: `python3 -c "print(1+.8*2/(1-.8),.8**6)"`. This hand calculation precedes the numerical simulations.

## Preregistered experiment

Let t0 = sqrt(2h/g), E0 = gh. Test h in {0.5,2} m, g in {1,9.81} m/s², e in {0,0.5,0.85,1}, step/t0 in {0.31,0.13,0.06,0.027}. Report individual outcomes. For dissipative runs, observe through 1.25 times the exact terminal time. For elastic runs, use 16 t0. Pair the first eight impacts present before the observation limit, with exactly one physical impact for e=0. In an aggregated tail, distinguish skipped impacts from completed events. Use the analytic extension at rest for times on or beyond accumulation.

1. For event localization, every paired time error divided by t0 and rebound energy error divided by E0 must be <1e-10. In e<1 trials the computed rest time must agree with the independent accumulation limit within 1e-10 t0. The e=1 trial must remain active at its horizon.
2. The projected grid's first collision must be late by no more than one step (allow 1e-12 t0 roundoff), and halving the nominal step gives a proportionally smaller *bound*. Record actual error on every grid. At least one trial must have first-rebound energy error >1% E0 while its local velocity restitution law holds within 1e-12 of release speed.
3. Test for post-accumulation chatter in e=0.5 and 0.85. At least one grid run must report a nonzero rebound after the exact rest time, while the localized trajectory rests. Separately, a binary-aligned elastic control h=1, g=2, dt=0.25 must keep both methods within 1e-10 on the first eight impact times and energies. This control can falsify an unconditional superiority claim.

Retain failed checks, each physical case, the complete algorithm settings and observed rates/errors. Deterministic simulation supports statements over these cases only.
