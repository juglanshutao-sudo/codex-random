# P01 · Can a logging event smear a stationary traffic jam?

Batch 20261201-003cd6c1. Preliminary design before registration. No simulations have been run.

## Mechanism and previous work

Lighthill and Whitham's traffic theory links flows to densities and derives kinematic waves and shocks. Its macroscopic scope motivates an idealized straight homogeneous road. [Original article](https://doi.org/10.1098/rspa.1955.0089) · [Read copy, pp. 317–319](https://courses.physics.ucsd.edu/2018/Fall/physics218a/Whitham_Lighthill%20Traffic%20Waves.pdf)

Ketcheson, LeVeque and del Razo use normalized flux f(u)=u(1−u) and derive the Rankine–Hugoniot jump condition. Substitution gives s=1−L−R for increased density across a shock. If L+R=1, the exact front stands still. [Riemann Problems and Jupyter Solutions, traffic flow](https://www.clawpack.org/riemann_book/html/Traffic_flow.html)

Droniou presents monotone fluxes, a scalar min/max Godunov flux (§2.2.3), and distinguishes the time-step-dependent original Lax–Friedrichs flux from its modified version (§2.2.2 footnote). The experiment isolates the effect of the original update's fixed per-step neighbor averaging at an observation interrupt. [Lecture notes](https://math.univ-cotedazur.fr/u/nkonga/Cours/FDFV/poly_jaca_droniou.cr.pdf)

## Prediction before computation

An observer schedules snapshots inside ordinary solver steps. A driver may split the steps at the snapshot times, introducing extra numerical updates into a physically unchanged model. Classical Lax–Friedrichs (LF) updates the central cell using the average of its neighbors minus dt/(2 dx) times the physical flux difference of those neighbors. An arbitrarily short LF step therefore can disturb a stationary front. Compare fixed-speed local Lax–Friedrichs with global bound α=1 (here called Rusanov with fixed speed) and exact Godunov flux as controls.

- **H1, primary.** For L=0.25, R=0.75 at a cell face, the first split substep of fraction ε ∈ {0.5, 0.1, 0.01, 0.001} displaces both neighboring cell averages to 0.5 under classical LF. Its integrated absolute departure obeys E1/[dx(R−L)]=1 to 1e−10 for every ε. Godunov's ratio remains below 1e−10. Fixed-speed Rusanov's ratio equals dt/dx to 1e−10. A discrepancy after controlling face alignment falsifies the corresponding prediction.
- **H2, exploratory endpoint.** At a fixed final time, splitting every macrostep into a tiny substep (ε=0.001) plus the rest raises the stationary LF integrated absolute error over the no-split run. Predict a factor of at least 1.25 on each of N=100, 200, 400. Record all ratios, including violations. A budget-matched half/half split separates placement from the addition of an update. A passive, interpolating observer can provide snapshots without feeding them back into the solver.

Use [-1,1], h=2/N, ordinary dt=0.5h, finish T=0.2 (20, 40, 80 ordinary steps), constant far-field ghost states and exact cell averages at initialization and at T. Place initial jump at x=0. Include a moving rightward front (0.15,0.65), its leftward reflection (0.35,0.85), and a uniform negative control (0.375,0.375). For each schedule and solver record step count, E1, max error, and accumulated boundary flux mass residual. Check density bounds to 1e−12, conservation to 1e−12 and passive-observer versus unsplit end state to 1e−12. Report moving-front errors against a cell projection of the exact moving step. A zero error for a flat road is an explicit counterexample to a blanket claim about logging.

The single-update identity predicts a finite effect as ε→0 for fixed h and a vanishing dimensional E1 as h→0. Multiple output times and practical solver choices are independent factors. This numerical experiment does not measure real traffic or demonstrate a defect in an external simulation package.

## Unrelated backup

Photometric period estimation on noise-controlled synthetic unevenly sampled star brightness: vary the observing window while preserving point count and compare peak selection under daily aliases for Lomb–Scargle and an independently implemented phase-folding score. A randomized-time negative control tests whether repeated nightly windows cause aliasing. This is an unexecuted alternative.
