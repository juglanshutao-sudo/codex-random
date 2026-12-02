# Burst or Step

A one-sample excursion and a new instrument regime can start with the same reading. This offline experiment measures how long a pulse survives before a penalized segmentation gives it its own level. The intended reader is an instrumentation analyst with a regular sampling interval and a calibrated set of possible levels.

![One noisy trace and the pulse-detection fractions for both losses and amplitudes](results/duration-response.png)

**Result within the declared simulation.** Across 24 paired noise traces at each of two pulse amplitudes, squared loss added an average of 1.917 extra cuts for isolated artifacts. Capped loss added zero. Both recovered the persistent step in all 48 cases. Four samples was the first *tested* pulse duration recovered in at least half the traces by the capped fit, at both amplitudes. The squared fit crossed that mark at one sample. A real two-sample state at level 5 was hidden by the capped fit on all 24 traces. The state and artifact controls receive exactly the same observations.

## Run it

From this directory, with Python 3.12 (verified on CPython 3.12.14 Linux). Fitting, experimentation and verification use the standard library and require no downloads.

```sh
python3 -B burst.py fit results/sample.json
python3 -B burst.py study /tmp/burst-study
python3 -B verify.py
```

For a different instrument, supply a JSON file with this schema. The two fits print half-open segment intervals, cuts and their penalized objectives. A cut at 3 means that sample 3 starts the next segment, counting from zero. The last sample's exclusive endpoint never counts as a cut.

```json
{"samples":[0,0,5,0,0,2,2,2,2],"levels":[0,2,5],"min_length":1,"penalty":4,"cap":2.25}
```

To sweep another set of durations, copy `protocol.json`, edit `duration_grid`, `pulse_levels` and any calibration settings, then run `python3 -B burst.py study /tmp/my-sweep --protocol my-protocol.json`. Pulse levels are absolute instrument readings. The configuration requires a pulse followed by a return to baseline before the persistent change. The CLI reports a configuration error to stderr and exits with code 2 for invalid input. Study outputs of the same names in the supplied destination are replaced.

## Outputs and scoring

- [Frozen protocol](protocol.json) gives the held-out seeds, controls and thresholds. Each seed produces one Gaussian noise sequence reused across durations, levels, labels and methods. All 216 record configurations use 24 independent noise draws at the **trace** level. The 816 trial/label/method rows include correlated comparisons. Independent testing uses the same data generators for both optimizers.
- [Per-trial records](results/trials.csv) contain the fitted cuts, ordered levels, objective, paired boundary assignments, step and event indicators, unmatched cuts and pointwise level errors. Reconstruct a signal with `study.record(protocol, seed, duration, pulse_level)`. Each draw is rounded to nine decimal places after noise is added.
- [Cell aggregates](results/cells.csv) include persistent-step recall, all-boundary recall, mean unmatched-cut count, level recovery, conditional matched-boundary error in samples and the fraction of recovered pulses. [Thresholds and primary verdict](results/summary.json) pool the isolated-pulse cells with equal weight. The protocol passes if extra cuts fall and the absolute recall loss is at most 0.10. This is a descriptive simulation criterion.
- A pulse counts as recovered when one segment has the correct pulse level and both endpoints fall inside the fixed ±1-sample tolerance. Matching all fitted cuts to true boundaries maximizes the number of distinct pairs, then minimizes total absolute distance. Extra cuts are unmatched predictions. The clean and artifact signals have one true boundary. State controls have three. Conditional localization error alone can hide missing boundaries, so read it alongside recall.
- [Example input](results/sample.json) and [its two fits](results/sample-fit.json) preserve seed 71000, pulse level 5 and duration 1. Both find the boundary at 36. Only squared loss returns boundaries 12 and 13. In the genuine-state interpretation those two cuts count as correct.
- The optional figure renderer uses matplotlib 3.10.8 (environment included NumPy 2.3.5). Run `python3 plot_results.py` in that environment to regenerate the PNG.

## Objective and exactness

On each proposed interval, sum the per-sample loss at each allowed level. For squared loss use $(x-l)^2$. For capped loss use $\min((x-l)^2,c)$, so the cap has squared-signal units. Add the same positive penalty for every internal cut. A minimum segment length in samples applies to both methods. The objective values describe different loss functions and have no common model-selection interpretation.

For each level, build a cumulative column of losses P. At endpoint t and level l the cheapest fit ending there equals P[l,t] plus the least eligible value of D[s] + penalty − P[l,s], over starts s at least m samples earlier. Here D[s] is the cheapest unconstrained prefix cost. Initialize D[0] to minus the penalty. The running minimum for each level admits one new feasible start per sample, so the solver uses O(nL) arithmetic operations and O(nL) storage for n samples and L levels. Backtracking recovers a minimizing partition. Exact ties prefer fewer segments, then the earliest last cut, then the lowest last level. Identical prefixes follow the same rule recursively.

Internally, binary floating-point inputs are converted to integer multiples of a common dyadic unit before evaluating costs. Optimality refers to the parsed numbers and finite level grid, with the final objective displayed as a binary float. Its magnitude must be representable for JSON export. Integer arithmetic has an additional bit-length cost. Unrestricted location estimation, unknown calibration, irregular time and online alarm latency are outside the model.

## Interpreting the transition

The synthetic persistent change is 0 to 2 at sample 36. Pulses start at 12. In a noiseless isolated pulse, leaving d saturated samples on the baseline costs d × 2.25. Two enclosing cuts cost 8. Three saturated samples cannot pay for the cuts. Four can when the fitted pulse loss is small enough. The measured four-sample transition depends on placement, noise, grid, penalty and duration constraint. Inclusion of the artifact level in the grid makes it easy for either fit to explain a sustained artifact. One cannot identify its physical cause from the samples alone.

Clean records returned the correct step and level at every sample for both fits. The one-sample level-3 pulse produced a squared-loss segment on 22 of 24 traces, while level 5 did so on 24 of 24. On all two-sample genuine-state controls the capped method recovered just the persistent boundary. Thresholds describe this tested grid and 24 seeds. Physical recordings, other pulse positions, drift and uncertainty in calibrated levels need separate evidence.

## References and attribution

- Fearnhead and Rigaill explain how bounded loss limits the benefit of inserting changepoints to fit extreme observations and give a robust dynamic programming method. Here the independent finite-grid solver measures the concrete duration at which a bounded pulse accumulates enough loss to pay for two cuts. The paper also evaluates real applications and online computation. [Changepoint Detection in the Presence of Outliers](https://arxiv.org/abs/1609.07363)
- The ruptures CostL1 documentation fits a median with summed absolute deviations, another way to change segment sensitivity. Both estimators here instead search calibrated levels. This study isolates the effect of truncation by holding the partition search fixed. It does not benchmark the ruptures package. [CostL1](https://centre-borelli.github.io/ruptures-docs/user-guide/costs/costl1/)
- The R changepoint documentation describes manual penalties, minimum segment lengths, exact PELT and SegNeigh searches and the convention of identifying the last observation in a regime. Our explicit zero-based interval output and fixed-penalty comparison make boundary conventions auditable. A remaining gap at V1 is the sensitivity of reported pulse thresholds to the manual penalty. [cpt.mean](https://search.r-project.org/CRAN/refmans/changepoint/html/cpt.mean.html)

The code, synthetic data and figure in this directory were created for this experiment; the included [0BSD license](LICENSE) covers them. The linked paper and documentation retain their authors' terms. No external implementation, dataset, diagram or text is redistributed. [Iteration history](ITERATIONS.md)

## How far does the four-sample threshold travel?

Run `python3 -B sensitivity.py /tmp/new-burst-sensitivity` to sweep three cut penalties, three loss caps, two burst amplitudes and all durations from one through twelve on the same 24 noise traces. With cap 2.25, penalties 2, 4 and 6 first recover a majority of bursts at durations 2, 4 and 6 respectively. With cap 1 and penalty 6, neither amplitude reaches majority within the tested range.

For an isolated noiseless pulse between sufficiently long correctly fitted background plateaus, the extra segment pays two cut penalties. Equality favors the fit with fewer cuts. The first integer duration giving a strict saving is one plus the floor of twice the penalty divided by the capped squared level difference. The observed majority thresholds agreed in all 16 cells where that predicted duration was tested; the other two cells ended before the predicted duration of 13. This comparison applies to the tested levels, noise and tolerance. [Thresholds and paired observations](results/sensitivity/)

The sensitivity output carries its own [effective design](results/sensitivity/protocol.json), including the actual duration, cap and penalty grids used to produce the observations.
