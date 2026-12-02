# Window Gauge

How accurately can a streaming monitor estimate a quantile when a client switches between short and long lookbacks? Window Gauge replays numeric measurements through three bounded samplers, checks predictions against exact suffix ranks, and ships a reproducible, paired-seed experiment.

**Finding.** At eight sample slots per 128 arrivals, temporal stratification reduced mean normalized rank error from 4.018% to 2.849% on the two prescribed ordered traces. The ratio was 0.709 (95% paired bootstrap interval 0.677–0.740), meeting the registered 15% improvement threshold and interval criterion. Periodic sampling had the smallest average error on those workloads. Pooled sampling performed best on both stationary controls. The measurements concern synthetic workloads and a fixed sample-slot budget.

![Mean rank error of three samplers on ordered and stationary traces, and sensitivity to the sample budget](evidence/comparison.png)

## Replay your measurements

Use Python 3.10+ from this directory. Measurement indices begin at zero and follow CSV row order. A single column named `value` holds finite numbers. The included synthetic example adds 30 to a repeating range from arrival index 80 onward. This short command writes the estimates for p50, p90 and p99, alongside the exact values and errors.

```sh
python3 -B run.py replay examples/step.csv --widths 19,37,64 --every 7 --pane 16 --budget 4 --seed 5 > replay.csv
```

At end 64, width 19, the requested indices are 45 through 63. The exact median is 7. Stratification returns 7 using five active samples. The pooled sample returns 9 using five active samples and has normalized rank error 0.15789. Inspect the entire trace at [evidence/replay.csv](evidence/replay.csv).

The client cycles through `--widths` beginning when the largest width has arrived, then queries every `--every` arrivals. Choose an integer budget that divides the pane length. Supply a different comma-separated `--percentiles` list, for example `10,50,95`, or change the seed. The exact audit harness keeps a raw window up to the maximum width. Each sampler has its own smaller state. A query can expand back into the declared horizon.

## Reproduce the study

```sh
python3 -B verify.py
python3 -B run.py study --out reproduced
```

The second command runs 24 seeds at budgets 4, 8 and 16 on four 8192-observation generators. Use a new or empty destination. Compare the three generated files with [the stored results](evidence/study). Add `--trace` to save all 515,808 individual estimates. A smaller pilot is `python3 -B run.py study --out pilot --seeds 2 --budgets 8 --trace`. For another independent batch, choose `--seed-start 24 --seeds 24`. Evaluations and verification use only the Python standard library. The figure can be regenerated using Matplotlib 3.10.8.

```sh
python3 -B figure.py evidence/study/summary.json comparison.png
```

## Methods and results

A pane contains 128 arrivals. **Pooled** uses reservoir Algorithm R to retain up to the designated number of records from a pane. **Stratified** subdivides the pane equally and runs a size-one reservoir in each time stratum. **Periodic** draws one seeded phase and reuses it in every stratum. Every representative carries an index. Only records in the requested suffix enter its quantile. For a random reservoir each included item has weight equal to its observed block size divided by its number of selected items before filtering. Systematic records receive equal weights. Each estimate is the first observed value whose cumulative weight reaches the requested percentile. A suffix with zero retained items has a blank estimate and receives rank error 1.

The target rank is ceil(p × window width). The score measures the distance from that rank to the interval of ranks occupied by the returned value, divided by width. This accounts for ties. The sawtooth ramps over 301 arrivals. The switch trace flips level every 37 arrivals with a per-seed starting phase. Both receive Gaussian noise with standard deviation 0.03. The controls are independent Gaussian observations and independent integers 0–7. Queries cycle across six widths and evaluate p50, p90 and p99. The primary comparison uses equal weights for the two ordered workloads. Confidence intervals resample the paired seed IDs, keeping correlated queries and all workload measurements together. See the [frozen protocol and four source comparisons](docs/protocol.md).

| Workload, eight slots | Stratified | Pooled | Periodic |
|---|---:|---:|---:|
| Sawtooth | 2.176% | 3.690% | 2.134% |
| Switching levels | 3.522% | 4.347% | 3.160% |
| Stationary Gaussian | 4.369% | 4.159% | 4.682% |
| Stationary tied integers | 1.453% | 1.215% | 1.521% |

On the switch trace at eight slots, p50 improved from 6.303% to 4.215% and p99 changed from 2.450% to 2.374%. At 16 slots, switch p99 favored pooled sampling (1.206% versus 1.251%). Full breakdowns by method, budget, workload, percentile, seed and alignment appear in [metrics.csv](evidence/study/metrics.csv). All methods returned estimates on every scheduled query.

The two ordered workloads combined had stratified/pooled errors of 1.720%/3.110% on aligned oldest boundaries and 2.860%/4.028% on cut boundaries. Only two of the 199 scheduled queries have aligned boundaries. They use specific end positions and widths, so this comparison is descriptive and cannot isolate the effect of alignment.

At eight slots and horizon 2048 the common ceiling was 136 timestamp/value records. Stratification peaked at 129 records in 129 blocks. Pooling reached 136 records and 17 blocks. Periodic sampling peaked at 128 or 129 records depending on phase. A block holds a start index, arrival count and list of slots. These record counts say little about implementation bytes when one method keeps more block objects. Query sorting also uses temporary memory. [Resources](evidence/study/resources.csv)

The exact window has no expiry ambiguity. The random estimates can miss the newest value in a narrow query and underrepresent a short-lived extreme. A periodic sampler can repeatedly select the same phase of a workload. Results use arrival order, specified widths and one seeded family per workload. The study does not establish bounds for adversarial streams, timestamp disorder, other ranks, or the state used by an optimized native implementation.

## Files and provenance

- [study.py](study.py) defines the public synthetic inputs, fixed seed namespaces, metrics and bootstrap. [gauge.py](gauge.py) implements the bounded samplers. The complete numeric input is generated from the protocol version `window-gauge-v1` and seed.
- [summary.json](evidence/study/summary.json) includes the machine-readable primary decision, intervals and stratified secondary results. [metrics.csv](evidence/study/metrics.csv) contains sufficient per-seed totals for the primary analysis. [resources.csv](evidence/study/resources.csv) reports measured records and block counts.
- [docs/stages.md](docs/stages.md) records the spike and verification, and [docs/charter.md](docs/charter.md) records project ownership and acceptance. [docs/protocol.md](docs/protocol.md) identifies the literature and limited comparisons used.
- The example, generators, figure, code and measurements were created for this project. Prior papers are cited through links. No third-party data, paper figures, fonts or code are bundled. The work used the Superpowers planning and test-driven development guidance, Python 3.12.14, and Matplotlib 3.10.8 for the figure.

## Follow-up on phase locking

A periodic sampler can miss almost every level of a repeating signal. Across the held-out ramp periods 32, 48 and 64, keeping a fixed offset increased mean rank error by 10.325 percentage points relative to resetting the sample offset in each block. For coprime periods 15, 17, 31 and 33, the fixed offset reduced mean error by 0.320 points. The study crosses all 16 sampler phases and tests 115,200 estimates. [V3 findings, limitations and raw data](docs/resonance-results.md) · [Predictions fixed before the experiment](docs/resonance-protocol.md)

[Independent review and verified code revision](docs/review.md) · [Project record](project.json)
