# Drift Null · experiment protocol

Batch 20261201-b19e74a3, P01, Drift Null project owner. Defined before running the study on 2026-12-01. Research value lies in quantifying the limits of using overlapping Hadamard variance (OHVAR) to estimate a noise floor in the presence of oscillator drift. The deliverable is a Python CLI for a uniform fractional-frequency record plus a reproducible finite-record experiment with an independent analytic prediction.

## Hypotheses and decisions

* H1. For any additive linear ramp, the OHVAR of a finite noisy record equals that of the same underlying noise, within numerical precision. Test a maximum absolute paired change below 1e-9 times the population white FM variance at each averaging time. The mean overlapping Allan variance (OAVAR) acquires (aτ)²/2 for slope a.
* H2. With iid Gaussian fractional-frequency samples of variance σ², both renormalized estimators have mean σ²/m, but the sampling dispersion can differ. Compare the measured estimator means against the closed forms within five Monte Carlo standard errors, and publish the relative standard deviations of both. No claim about the direction of the spread is assumed.
* H3. For y(t)=q t² with q nonzero, OHVAR acquires (2qτ²)²/6 above the noise floor. A quadratic drift thus supplies a countercondition to any interpretation of OHVAR as trend-agnostic. Evaluate OAVAR against the finite set of analytic difference means. Exact noise-free polynomials must agree within 1e-10 relative or 1e-28 of σ² in near-zero cases.
* Scope. Performance means fidelity to the intrinsic white noise floor for specified scenarios. OHVAR and OAVAR are distinct population measures in general. This does not estimate instrument aging or stability for measured hardware.

## Controls and data

Use 1024 independent seeded records (master seed 20261201), N=192 fractional-frequency samples at Δt=2 s. Across the three conditions (noise only, linear ramp, quadratic drift) reuse each base record so H1 is paired. Use σ=1e-11 per sample, a=5e-13 per s, q=2e-15 per s² and t_i=(i-(N-1)/2)Δt. Test m=1,4,16,48,64 (τ=mΔt), including a single final Hadamard term. Variance always uses all starts admitting two or three complete disjoint blocks, respectively, with stride one; neither records nor estimators are detrended. Sample standard errors use independent records as their units. Five-SE checks detect implementation-scale departures from the analytic means and are not simultaneous confidence intervals. Save every trial estimate, raw example input, model settings, counts and formulas.

## Reference bar

* W. J. Riley, NIST SP 1065 (2008). Inspected sections 5.2.4 and 5.2.8–9 and Tables 29–30 of the handbook. Follow normalization, data counts and compare to its nine-point NBS example. [Handbook PDF](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication1065.pdf)
* AllanTools official statistics documentation. Inspected frequency/phase input conventions and the Hadamard phase formula. Require agreement between frequency-domain block calculations and a separately implemented third phase difference. Its wider set of noise statistics is outside the project. [Statistics functions](https://allantools.readthedocs.io/en/stable/functions.html#allantools.hdev)
* Neil Ashby and Bijunath Patla, Simulations of the Hadamard Variance (online 2015, issue 2016). Inspected the abstract's motivating example of drift masking intrinsic noise and its simulation comparison. Use independent record-level scatter and analytic means. The paper studies a broader noise family and single-record interval calibration. [Paper](https://tf.nist.gov/general/pdf/2787.pdf)
