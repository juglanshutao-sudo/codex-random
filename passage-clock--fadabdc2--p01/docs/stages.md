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

At the close of V1, independent review and V3 refinement remained open. The registered law family assumes constant holding probability throughout each chain. Each batch record stores sufficient sums and its seed, while individual path histories can be regenerated from that seed.

## V2 · certify the integer budget and render the actual batch size

All three independent reviewers reproduced the archived experiments and found a supported custom input where binary64 rounding yielded too few trajectories. The integration agent changed the budget decision to interval arithmetic on the logarithm of the exact rational miss probability. Directed decimal bounds expand in precision until their integer ceilings coincide; the exact one-trial boundary is tested before taking logarithms. A probability of 949999999999999999/1000000000000000000 now needs two trials. A probability of one in 10¹⁷ needs 299573227355399098. In addition to the regression inputs, 1,770 rational inputs with denominators 2–60 satisfied both threshold inequalities by exact exponentiation. All three registered CSVs still reproduce byte for byte.

The figure renderer now obtains the number of trajectories per batch from the supplied CSV. Alpha's four-path input produced the expected four-path axis label. The registered study uses 64 trajectories per batch.

## V3 · Sample the duration of a rare success

After reading the three independent reports and the V2 changes, the owner built a separate upper-conditioned arm for every registered chain. Beta's per-state harmonic recurrence became an actual rational-transition sampler. In addition to the Grinstead–Snell absorption-time reference and Rosenthal's ordinary path simulation, the owner checked the h-transform against the kernel and fair-walk example in §3.4 of the Probability Theory II notes. A second, reversed-drift arm checks the original rare probability in three homogeneous adverse walks without reading h. The original experiment and its three result tables are preserved.

The extension design locked 64 × 64 paths per arm and a four-standard-error discrepancy screen. All 36,864 conditioned paths reached the upper boundary. The three independent reversed-drift arms contributed 12,288 complete paths. The width-20 conditional mean was 50.8125 ± 0.2905 steps. Its independent reweighted rare-event estimate was 9.672 × 10⁻⁷, with exact probability 1/1,048,575. Small exact path-tree enumeration distinguished correct conditioning from a reflecting-boundary negative control on both holding laws. Independent analytic generating-function checks matched the rational probabilities and durations exactly for every registered homogeneous law.

Run `python3 -B verify.py` from the project root to reproduce all six archived tables and run V1, V2 and V3 acceptance checks. V3 research data, statistical uncertainty, transition-cost comparisons and limitations appear in the [extension report](conditioned-results.md). The technique depends on a known harmonic function, and the independent probability estimator applies to homogeneous adverse drifts.

## V4 · Preserve sub-grid transition probabilities in ordinary walks

Final reviewer gamma found that an upper move of probability 1/10¹⁷ from the only interior state becomes unreachable when both floating cutoffs round to one. The new ordinary-walk sampler checks the three rational category masses for each state. A positive mass below 2⁻⁵³ or a positive interval with equal rounded endpoints activates exact integer sampling for that state. It uses the common denominator of the input fractions, integer cumulative weights and Python's rejection-based uniform `randrange`. Other states retain their seeded 53-bit uniform draws.

Verification drives the actual trajectory loop with controlled tickets. For the original reproducer, ticket 10¹⁷−2 exits downward and ticket 10¹⁷−1 exits upward. Mirror and holding controls force the lower and upper cutoff neighbors. Additional controls exercise a half-spacing category with distinct binary64 thresholds and a category exactly one spacing wide. The original code failed the new regression on its first draw. The fixed sampler passes it together with the registered V1–V3 tests. All six archived CSVs replay byte for byte. Run `python3 -B verify.py` for the combined acceptance check.

The sampling correction concerns representability of individual moves. It preserves a positive event's modeled probability on the integer branch; observing such events in an uncontrolled finite experiment still requires sufficient trials. The separate floating deterministic solver retains the numeric limits documented above.
