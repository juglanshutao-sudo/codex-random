# Stage record

## V0 · Registered analytic and empirical feasibility test

Goal: determine whether a modest fixed budget can show repeated zero-hit batches in a small chain with a known positive upper absorption probability. The charter was written before the spike. The runnable spike uses integer draws from three equally likely outcomes. Run `python3 -B evidence/v0.py` from this directory's parent, the project root. Result: 71/4,096 hits and 18/64 empty batches. Analytic u=1/63 predicts 22.985 empty batches. [Saved stdout](../evidence/v0.txt)

## V1 · Full registered benchmark

Expanded the spike into a configurable script with two independent deterministic methods, an upper-conditioned duration calculation, an exact detection-budget interpretation, nine registered cases, stratified evidence tables and a static figure. The near-fair control tests cancellation sensitivity, and fair and barrier holding variants separate duration from endpoint odds. The V1 simulator uses a hashed per-case/per-batch seed and uniform random draws, so its samples differ from the V0 feasibility run.

```sh
python3 -B passage.py
python3 -B verify.py
python3 -B figure.py
```

Verification produced 9 cases, 101 interior states and 36,864 simulated paths. All closed-form, holding, solver-agreement, miss-frequency and budget-neighbor checks passed. The three regenerated CSV files matched the archived copies byte for byte. The largest observed solver discrepancy was 2.67e−15. The rarest event had zero observations, leaving its empirical conditional duration unavailable.

Independent review and V3 refinement remain open. The registered law family assumes constant holding probability throughout each chain. Each batch record stores sufficient sums and its seed, while individual path histories can be regenerated from that seed.

## V2 · certify the integer budget and render the actual batch size

All three independent reviewers reproduced the archived experiments and found a supported custom input where binary64 rounding yielded too few trajectories. The integration agent changed the budget decision to interval arithmetic on the logarithm of the exact rational miss probability. Directed decimal bounds expand in precision until their integer ceilings coincide; the exact one-trial boundary is tested before taking logarithms. A probability of 949999999999999999/1000000000000000000 now needs two trials. A probability of one in 10¹⁷ needs 299573227355399098. In addition to the regression inputs, 1,770 rational inputs with denominators 2–60 satisfied both threshold inequalities by exact exponentiation. All three registered CSVs still reproduce byte for byte.

The figure renderer now obtains the number of trajectories per batch from the supplied CSV. Alpha's four-path input produced the expected four-path axis label. The registered study uses 64 trajectories per batch.
