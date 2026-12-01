# Experiment history

## V0 · Can a changing suffix be queried safely?

Implemented timestamp filtering, inverse-inclusion weights, nearest-rank scoring with ties, and three samplers. A 760-arrival discrete stream shifts from levels 0–18 to levels 100–118 at zero-based index 630. Six query times bracket the change at widths 49, 241 and 512. Running `python3 -B spike.py` produces [54 observed rows](../evidence/v0.csv). At end 621 the 49-arrival window retains three stratified representatives and one pooled representative. Both estimates have normalized p90 rank error 0.04082, while the periodic estimate has error 0.46939. Expanding back to width 512 gives 32 and 33 surviving random representatives. Four tests checked the cut boundary, tie scoring, retention bound and every admissible suffix on a full-retention configuration. A single workload and seed left the primary performance question open.

## V1 · Predeclared comparison and replay

Added the paired 24-seed experiment, three budgets, two stationary controls, whole-seed bootstrap, grouped export, optional raw traces and CSV replay with input validation. Registered data generators use SHA-256-separated random streams. Ran the full default study with Python 3.12.14. It scored 515,808 estimates across 199 scheduled windows per run, with zero missing. The registered ratio was 0.70894 and its 95% interval was 0.67728–0.74048. The two controls favored pooled sampling at eight slots. The aligned subset represents two distinct query times. Changes of horizon and runtime memory accounting beyond record slots remain interpretation limits.

The executable `python3 -B verify.py` passed seven tests, compared a fresh seed-0 computation with stored metrics and resource rows, recomputed the primary ratio, and verified the V0 and user-input replay CSVs byte for byte. The full results used these SHA-256 hashes.

```text
a70d76eaa6f55a3155a6de9ef2935bb4f54193e0134c700caea0dfb37a4c5a0a  metrics.csv
ca907ffa83eb404c2499b8cf502eab2aff9200af4257b6db06d69a191082bbf4  resources.csv
c25745997de87f6a89534fc1e2dce2cfa3200ec0bd275c17131d7f6ae2c7ce06  summary.json
```

Independent review and post-review iterations are coordinated by the batch owner.

## V2 · exact percentile boundaries in custom pane sizes

Three independent reviewers found that a partially filled pane could have a non-binary rational sampling weight. Accumulating that weight as a float skipped the first observation whose cumulative mass equaled the requested percentile. The integration agent preserved integer weights for complete and divisible panes and used exact fractions for the fractional remainder. In the two review fixture replays the p75 estimates now select 760 and 739426. The regression first failed at 800 versus 760. A fresh run of all 24 registered seeds and three budgets reproduced all archived tables byte for byte, including the primary ratio and paired interval. [Independent example](reviews/P02-beta.md)
