# Pendulum Clock

A method can keep a pendulum’s energy close to its starting value and still make a poor clock. At a release angle of 0.3 rad and 64 force calls per period, velocity Verlet had a peak relative energy error of 0.00242. Classical RK4 reached 0.06185, yet its 80th descending crossing arrived just 0.000715 periods late. Verlet arrived 0.03186 periods early.

This reproducible experiment lets numerical-analysis students compare three fixed-step solvers under an equal, measured force budget. An analytic nonlinear period gives every crossing a known timestamp. The period stretches from 6.319 to 23.660 across the four release angles.

![Peak relative energy error and absolute crossing error for small-angle and near-separatrix librations](evidence/clock-errors.png)

Each column uses 80 exact periods at the indicated starting angle. The absent timing points at 3.12 rad and 32 calls mark numerical trajectories that crossed the energy barrier in angle space. The top panels retain their measured energy errors.

## Reproduce

Tested with CPython 3.12.14 on Linux. In a fresh virtual environment, run the following commands in this directory. The case command saves the full trajectory, descending crossings and per-method diagnostics. The sweep records all 48 runs and the three hypothesis decisions.

```sh
python -m pip install -r requirements.txt
python study.py case --amplitude 2.5 --periods 8 --calls 64 --out output/example
python study.py sweep --out output/sweep
python figure.py output/sweep/runs.csv output/clock-errors.png
python phase_study.py --out output/phase
python -m unittest discover -s tests -v
python protocol/v0_probe.py
```

The example uses 512 calls for each integrator. Its peak relative energy errors are 0.06526 for symplectic Euler, 0.004579 for Verlet and 0.04767 for RK4. Changing the output directory preserves earlier comparisons. Compare a rerun with the included files using `diff -r evidence/sweep output/sweep` in the tested environment. Other math libraries can differ in the final digits.

## Equations and accounting

The state follows q′ = p and p′ = −sin(q), with initial q = A, p = 0 and g/L = 1. Angle is measured in radians and time in units of √(L/g). The Hamiltonian is H = p²/2 + 2 sin²(q/2). The exact libration period is P = 4K(m), with m = sin²(A/2). The implementation evaluates K through its complementary parameter cos²(A/2), retaining precision near π. Descending zero crossings occur at (j + 1/4)P, with j starting at zero.

For a budget B and horizon T, symplectic Euler takes B kick–drift steps. Velocity Verlet takes B−1 kick–drift–kick steps and reuses the previous endpoint force. Its additional initial call is included. Classical RK4 takes B/4 full steps. Each method reaches T exactly on its own uniform mesh. A counter increments inside the force function. Reference calculations and postprocessing sit outside it. Equal force work allows different step sizes, and does not establish equal elapsed runtime.

- **Energy excursion** is max |H/H₀−1| over recorded time steps. **Energy drift** is the signed late-window mean minus the early-window mean of H/H₀−1. The sweep uses five exact periods at each end. Trapezoidal averages clip the window boundaries by linear interpolation. Short custom cases use up to half their run per window.
- **Period bias** is the median of the first five complete descending-crossing intervals, divided by P, minus one. Cubic Hermite interpolation uses angles and momenta at bracketing step endpoints. Cases with fewer than six crossings leave the metric blank.
- **Crossing error** is the signed time difference divided by P for the latest reference crossing matched by all three solvers. A positive value is late. The CSV gives the one-based ordinal and actual event count. This measure retains missed and extra cycles. An observed |q| ≥ π flags escape from the initial libration well. Such groups are excluded from timing rankings.

## Results

The thresholds and experiment matrix were recorded before the production runs. All 48 combinations were retained. The claims below are supported within this finite matrix. [Preregistration](protocol/preregistration.md) · [All runs](evidence/sweep/runs.csv) · [All crossing times](evidence/sweep/crossings.csv) · [Hypothesis decisions](evidence/sweep/summary.json)

| Test | Result |
| --- | --- |
| H1. At 64 calls/period, is Verlet’s absolute drift at most 10% of RK4’s at A = 0.3, 1.5 and 2.5? | Yes for all three. Verlet spans 2.65×10⁻⁹ to 3.49×10⁻⁸, RK4 spans 0.0580 to 0.404. Small drift can coexist with energy oscillation. |
| H2. At 0.3 rad and 256 calls/period, is RK4’s early absolute period bias at most half Verlet’s? | Yes. RK4 gave 7.48×10⁻⁷ and Verlet 2.51×10⁻⁵. |
| H3. Do the best energy and timing methods ever differ? | Yes. Six of the 15 eligible amplitude/budget groups had distinct unique winners. The remaining group, 3.12 rad at 32 calls/period, crossed the barrier in every method. |

At 3.12 rad the initial energy is only 0.0002331 below the separatrix energy of 2. Even at 256 calls/period, RK4 recorded 142 descending crossings in 80 physical periods. Its 80th crossing arrived 30.90 periods early. Energy loss shortens the period of a nonlinear libration, so a modest fractional energy error can produce a large timing error there. The record concerns a deterministic, undamped mathematical pendulum. It does not quantify errors from drag, forcing, measurement noise, or finite precision at the separatrix itself.

## Same orbit, different release point

The turning-point experiment starts at (A, 0). A second launch at the bottom with upward speed 2 sin(A/2) lies on the same constant-energy orbit. Its first descending crossing is at P/2. Holding the integration mesh fixed within each pair isolates sensitivity to the starting point. The extension covers five angles, four budgets and three solvers over 80 periods. [Phase protocol](protocol/phase-study.md) · [Paired outcomes](evidence/phase/pairs.csv) · [Per-launch measurements](evidence/phase/runs.csv) · [Raw events](evidence/phase/crossings.csv)

| Orbit amplitude (rad) | Both confined | Bottom launch alone escaped | Both escaped |
| ---: | ---: | ---: | ---: |
| 0.30 | 12 | 0 | 0 |
| 2.50 | 12 | 0 | 0 |
| 3.00 | 7 | 5 | 0 |
| 3.08 | 3 | 9 | 0 |
| 3.12 | 3 | 6 | 3 |

**Release phase changed survival in 20 of 60 deterministic pairs.** All 20 were bottom-only escapes. At A = 3.12 and 256 calls/period, the exact energy gap below the barrier was 0.000233112. Velocity Verlet’s bottom launch first stepped outside the initial well at t = 4.71375. Its turning-point launch completed 80 descending crossings within the well. Symplectic Euler also escaped only from the bottom at this budget. RK4 remained in the well for both starts but its 80th crossings arrived 30.90 and 31.12 cycles early. These times and rankings describe the stated meshes and 80-period horizon.

The 37 pairs confined in both launches supply timing comparisons. The other 23 retain their measured escape and energy diagnostics, with paired libration timing left blank. Escape time is the first sampled endpoint at or beyond ±π. The threshold can be crossed between endpoints. The extension records absolute unwrapped angle, event count and initial energy so this distinction can be audited. Run a chosen orbit with `python phase_study.py --amplitudes 3.12 --calls 256 --periods 80 --out output/near-barrier`.

## Independent checks

Three V1 reviewers checked the literature, implementation and reproducibility at commit `864d26c`. Reproduction regenerated the main sweep, figure and sample trajectory byte-for-byte. Two reviewers identified loss of precision in custom very-small-amplitude energy estimates. The V2 change normalizes subnormal-energy trajectories before squaring. At 4×10⁻¹⁶² rad and 256 calls/period, peak relative errors are 0.0124234 (Euler), 0.000150745 (Verlet) and 0.00000635934 (RK4). The V1 archive still matches its original hashes. The original thresholds and data first appeared in the same Git snapshot, so Git history alone cannot establish their order. [Literature](reviews/literature.md) · [Methods](reviews/methods.md) · [Reproduction](reviews/replication.md)

## References and scope

- The derivation, conserved quantities and backward-error analysis in Hairer, Lubich and Wanner motivated tracking both energy oscillation and secular change. The experiment operationalizes those quantities over 80 periods on one Hamiltonian. [Geometric numerical integration illustrated by the Störmer–Verlet method](https://doi.org/10.1017/S0962492902000144)
- The oscillatory analytic solutions and period calculation in the nonlinear-pendulum literature supply the independent time reference. Here each event is compared directly with that orbit’s quarter-period sequence. [On the Power Series Solution to the Nonlinear Pendulum](https://doi.org/10.1093/qjmam/hbac013)
- SciPy’s documented elliptic-integral parameter convention fixes the reference computation. The V0 probe checks it against both the arithmetic–geometric mean and independent DOP853 events. [SciPy elliptic integral](https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.ellipk.html)

P01, batch 20261201-993475da. Original solver code, tests, plots and synthetic trajectories were written for this project using Python, NumPy, SciPy, Matplotlib and unittest. Publications are cited as references. No third-party code or data is bundled. NumPy, SciPy and Matplotlib retain their respective upstream licenses. [Iteration record](protocol/iterations.md)

## 独立终验与交付

本批验收所用代码为 `b25c329ce`。各项复核均保留原始发现及修正后的结论。[独立评审](reviews/README.md) · [批次报告](../_lab/batches/20261201-993475da/report.md)
