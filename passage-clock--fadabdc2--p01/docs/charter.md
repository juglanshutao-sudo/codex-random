# Preregistered study | Passage Clock

Claim #610, batch 20261201-fadabdc2, 2026-12-01. Intended audience: stochastic-process researchers and instructors choosing a simulation budget. An earlier thermal interface candidate overlapped remote claim #81 and was replaced before implementation.

Measure upper-boundary probability u, mean time to either boundary t, mean time to the upper boundary **among paths reaching it**, and the probability of zero upper hits in a fixed-size independent simulation batch. Count every holding step in the duration. Record misses as missing conditional estimates. Show an infrequently seen endpoint together with the trajectories needed for a 95% detection probability.

## Design locked before V0

- Inputs are finite discrete-time nearest-neighbor walks from a specified interior state between absorbing 0 and M. The embedded upward probability may vary by state. Holding probability is common to interior states.
- Independent deterministic methods are an exact rational first-difference boundary-value calculation and a floating-point tridiagonal solve using the transient transition block Q. Falsify deterministic agreement if relative error exceeds 1e-10 on any registered state for u, t or the conditional upper duration.
- Controls include a fair walk with u=i/M and t=i(M-i), a near-fair walk, a duplicated fair walk with holding probability 1/2, unfavorable and favorable drift, a variable-drift barrier, and increasing interval width. Reject the holding identity if rational probability changes or either mean time fails to scale by 1/(1-s).
- A batch holds n=64 independent paths. There are B=64 independent seeded batches per case. Compare the observed fraction without upper hits with (1-u)^n. Report Wilson 95% intervals across batches. Check a systematic disagreement if the exact expected miss count is more than four binomial standard deviations from the observed count (allow one count of discreteness). Report interval misses as observed; no multiple-testing adjustment. Simulation counts are fixed before results.
- Base seed 20261201. Use raw batch totals sufficient to recover mean times, standard errors and conditional estimates. Include individual seeded rerun capability through input configuration. Budget calculations assume independent complete trajectories, with no horizon truncation.
- V0 targets rare-event visibility on a six-state-edge homogeneous walk with i=1, M=6 and up probability 1/3 (upper hit probability 1/63). V1 expands the two-method experiment and deterministic/Monte Carlo checks to the full grid. Independent review and subsequent V3 are separate stages.

## Execution plan

1. Run a fixed-seed analytic-versus-walk spike in evidence/v0.py and save its actual terminal output.
2. Implement the rational and matrix solvers in model.py, with closed-form, reflection, holding and conditional-duration checks.
3. Add the reproducible experiment CLI in passage.py, including tables, seeded batches and a standard plotting script. Use study.json as the complete authoritative input.
4. Document exact methods, results, benchmarks, references and limits, then regenerate evidence in isolation with verify.py.
