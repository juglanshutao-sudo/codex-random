# Thermal Step Atlas

Two insulated bodies start at 1 K and 0 K. A forward step of 1.25 seconds takes the hotter body to **−0.25 K**. Total energy is still exactly 1 J. The step even falls inside the linear stability bound of 1.6 seconds. This experiment lets you inspect that discrepancy on your own thermal network and quantify the price of switching to an implicit solver.

## Run

Tested with Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and mpmath 1.3.0 on CPU. Input/output temperatures and diagnostics use float64; small stiff systems use higher internal precision. No service, model, or hardware is required. From this directory:

```sh
python3 -m pip install 'numpy==2.3.5' 'scipy==1.17.0' 'mpmath==1.3.0'
python3 atlas.py limits examples/two-node.json
python3 atlas.py trace examples/two-node.json --step 1.25 --duration 1.25
python3 atlas.py scan examples/star.json > star-scan.csv
python3 atlas.py budget examples/star.json --tolerance .05
./verify.sh
```

A JSON network contains `capacity` (J/K), `temperature` (initial Kelvin), and `edges` of the form `[i,j,conductance]` (W/K). IDs are zero-based. List every undirected edge once. One to 256 nodes, positive capacities and conductances, nonnegative initial temperatures, constant coefficients, no sources or ambient reservoirs. Disconnected components and isolated nodes are valid. A resistor-only model or a boundary heat source needs different equations. The optional name is descriptive.

`limits` prints the two bounds in seconds (null for an edgeless graph); `trace` sends one row per node-vector per time step for each method to stdout; `scan` performs eight step-size comparisons, each with both methods. Default duration is eight local bounds; pass `--duration` in seconds to observe more steps. Each experiment ends at the same requested time, shortening the last step as needed. The nominal step can exceed the observation window, in which case the only actual step is the duration. Trace validation failures or numeric overflow exit nonzero; discard a partial export on error. Scan records the last valid step of an overflowed run under `numeric_range_exceeded`.

## Reading the result

The graph Laplacian L has diagonal incident conductance and off-diagonal negative conductance. The heat balance is C dT/dt = −LT. Forward Euler uses edge fluxes. At or below min(Cᵢ/Lᵢᵢ), its updates are convex combinations of previous temperatures. At or below 2/λmax the homogeneous step is bounded in the capacity-weighted norm; at equality the fastest mode can alternate without decay. Here λmax belongs to the symmetric matrix C⁻¹ᐟ² L C⁻¹ᐟ². Implicit Euler solves (C + hL)Tnew = CTold by a cached Cholesky factorization. Its temperature gain for one mode is 1/(1+hλ).

The spectral reference subtracts each component's weighted mean, propagates the positive modes exponentially, and restores its own mean. Check peak and end capacity-weighted RMS temperature error (K), the largest excursions beyond *each component's* initial range (K), maximum absolute component heat drift (J), and peak backward equation residual (J). Explicit forward steps record zero for the inapplicable solve residual. Times in nanoseconds measure stepping and Cholesky setup, excluding reference and diagnostic work. Counts separate edge evaluations, factorizations and triangular solve pairs. Absolute timings depend on BLAS and machine load.

## Findings and evidence

* **H1 supported for the specified example.** On the two-body pair, forward Euler gives (−0.25, 0.3125) K. The corresponding implicit solution is approximately (0.5122, 0.1220) K. [Actual step trace](evidence/two-node-trace.csv)
* **H2 supported for the specified mode.** With hλ = 4, implicit Euler retains 0.2000 of its initial contrast. The reference retains 0.01832. At a fixed one-second horizon, halving h from 0.1 to 0.0125 seconds gives observed orders converging to one for both methods. Constant temperature stays constant even on an explicitly supercritical step. [Measured values](evidence/checks.json)
* **Averages can hide early error.** On the star, a forward step at one quarter the positivity bound gave peak WRMS error 0.2605 K, versus 0.00108 K at the end. The data retain both measures. [Star](evidence/star.csv) · [pair](evidence/two-node.csv) · [chain](evidence/chain.csv) · [islands](evidence/islands.csv)

[Design, preregistered scope and three source comparisons](DESIGN.md) · [Stage evidence](STAGES.md). The experiment addresses small, deterministic, insulated lumped networks. The bounds follow the linear model; these numbers do not calibrate real thermal materials. No sparse scaling claim, adaptive integration, nonlinear radiation, phase transitions, or hardware validation. All example data and implementation were created for this experiment. Dependencies are NumPy and SciPy (BSD-3-Clause) and mpmath (BSD-3-Clause); reference implementations were inspected, with no source incorporated.

## Precision on stiff graphs

Weak bridges can place a physically excited positive mode almost on top of the stationary eigenvalue. The precision check compares the slow rate times 1e−10 to the dense solver's roundoff scale (n times machine epsilon times the fastest rate). A flagged component is rebuilt from its original edge list and diagonalized at increased decimal precision. Before an implicit factorization a second check bounds its condition number by cond(C)(1+hλmax). A flagged solve uses high-precision Cholesky assembled from the original edges. The solve residual is measured on the actual rounded output using pairwise fluxes. In extremely stiff graphs, even tiny temperature rounding can give a measurable flux residual. The physical temperature trajectory, heat drift, and flux residual remain distinct diagnostics.

The multiprecision eigenproblem is limited to 32 nodes per flagged component and the multiprecision implicit system to 32 total nodes. Larger flagged cases exit with a precision diagnostic. Ordinary examples continue to use the dense float64 solver. This is an engineering condition estimate; fixtures validate analytic stiff families, and do not provide an interval-arithmetic error certificate. Inspect `limits` for reference fallback components and `scan` for the count of high-precision factorizations.

## Choosing a step from an error budget

`budget --tolerance ε` gives a conservative step per method. Its target is peak weighted RMS error at grid points divided by the weighted RMS of the initial temperature contrast about each component's equilibrium. For a constant starting field the exact arithmetic error is zero. Compare the measured ratios for four graphs and a shortened final step. [Post-review experiment](evidence/multiscale.json)

For a decaying mode with z=hλ, let b=exp(−z) and let a be the Euler gain. At z≤1 forward gain is nonnegative, b−a≤z²/2, and 1−b≥z/(1+z). Thus the one-step discrepancy divided by 1−max(a,b) is at most z(1+z)/2. For backward Euler the numerator is [1−(1+z)exp(−z)]/(1+z), with the bracket equal to the integral of x exp(−x) from 0 to z. Dividing by 1−a gives at most z/2. When every step satisfies its ratio bound ε, the accumulated scalar gain discrepancy is bounded by ε by induction: an existing discrepancy shrinks by at least the factor max(a,b) and the newly introduced error is at most ε[1−max(a,b)]. Orthogonality in the capacity norm extends this to the whole graph. This exact-arithmetic truncation bound includes a shortened final step. Floating-point error and model error are additional.

The earlier [HeatLedger](https://github.com/juglanshutao-sudo/codex-random/blob/286b1aed9793bb7a8c4e368111c149986162b295/heat-ledger--5abd1a--p03/README.md) compares integration methods on a uniform rod under a fixed work budget. This study tests local positivity, component energy and spectral stability on heterogeneous insulated graphs, including disconnected networks and stiff bridges.
