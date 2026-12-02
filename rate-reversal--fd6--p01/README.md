# Rate Reversal · 比率折面

For analysts comparing two populations with different stratum composition. Feed the command a table of binary event counts and a target population. It reports each stratum's exact contribution, tests for strict Simpson reversal and tells you which signs remain possible when a stratum has no observations.

## Try it

From this directory, using Python 3.8+ with the standard library:

```sh
python3 -B reversal.py --help
python3 -B reversal.py analyze examples/reversal.csv
python3 -B reversal.py analyze examples/missing.csv
python3 -B reversal.py study /tmp/rate-reversal-study
python3 -B -m unittest -v
```

In the [complete example](examples/reversal.csv), A has higher event rates than B in both strata. Its crude event rate is nevertheless lower by 43/110. With half the target population in each stratum the difference is +1/10. The symmetric decomposition attributes +1/10 to within-stratum rates and −27/55 to composition. Inspect the [exact audit](data/reversal.json). Removing A's easy-stratum observations gives −7/20 to +3/20 under the same target. The [missing-cell audit](data/missing.json) identifies assignments attaining each endpoint.

## Input and output

CSV (UTF-8, one row per stratum) has six uniquely named columns:

| Column | Meaning |
| --- | --- |
| stratum | Unique nonempty identifier |
| weight | Nonnegative target count or mass, entered as an integer, fraction or decimal. At least one positive weight is required. |
| a_events, a_total | A's binary successes and population count, both nonnegative integers, with events ≤ total |
| b_events, b_total | Corresponding counts for B |

Every stratum in the target and the populations must be represented explicitly. If a cell has no observations, enter 0,0. With positive total, zero events means an observed rate of zero. The program normalizes target weights to sum to one. A group's crude rate uses its own totals. A group with no observations has a null crude rate. Positive denominators represent fully known rates for this descriptive analysis.

The JSON uses exact rational strings, including whole-valued rational outputs. Missing rates are null. Each missing-rate witness identifies a group, stratum and binary endpoint. Combine it with all observed rates and the stated target shares to reconstruct the bound. The complete-data decomposition and reversal indicator are null whenever either group lacks a stratum rate. A tie in any stratum precludes strict reversal.

## Research and reproduction

Across 7,500 equally weighted synthetic configurations with a single masked rate, the sharp bounds correctly classified 2,920 signs and abstained on 4,580. The zero-fill baseline made 2,500 incorrect calls. Every analytic endpoint equaled a separately evaluated corner and both assignments attained their claimed values. The finite-grid retention hypothesis was supported. [Experiment report](docs/RESEARCH.md) · [Raw cases](data/trials.csv) · [Summary and confusion matrices](data/summary.json)

[Registered design](DESIGN.md) · [Iteration log](docs/ITERATIONS.md) · [Source and data license](LICENSE). Project owner is batch 20261201-fd6c785e3e, P01. The two CSV examples and the full synthetic population were constructed for this project. No external observations or third-party code were incorporated.

### Sensitivity to the choice of standard population

Run `python3 reversal.py mix examples/missing.csv examples/hard-standard.csv` to compare two standards on the same strata. The second CSV supplies one nonnegative weight per stratum. The command normalizes each population separately, then varies the second population’s share continuously from 0 to 1. It reports the sharp contrast bounds at every change and the certified sign on each intervening open interval. In this example the lower bound first touches zero at share 7/9. Only a share strictly above 7/9 certifies a positive contrast. [Example output](data/mix.json)
