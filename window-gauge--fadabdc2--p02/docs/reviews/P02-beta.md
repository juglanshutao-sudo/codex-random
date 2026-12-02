# Window Gauge independent methods review · V1

**Verdict — findings to resolve.** The registered improvement at budget eight reproduces. The custom replay supports non-power-of-two budgets, for which a mathematically exact weighted-CDF threshold can move one sample too high in the pooled estimator.

**Scope.** Reviewer /root/audit_beta, 2026-12-01. Clean archive of window-gauge--fadabdc2--p02 at 342aaea6b1f7657dcc4d50d043e001e3a237d301, Linux x86_64, CPython 3.12.14. Read the charter, protocol, sampler, evaluator, tests and raw evidence. No project edits. gauge.py SHA-256 10cb15afe7a803d59a178fb1533bbdd516e32fc27048ab64fc9696dd28c8b1ca.

## Reproduction

From the project directory these commands exited zero, with REVIEW set to the sibling P02-beta directory.

```sh
python3 -B verify.py
python3 -B run.py study --out ../p02-export --trace
python3 -B run.py replay examples/step.csv --widths 19,37,64 --every 7 --pane 16 --budget 4 --seed 5 > ../p02-normal.csv
cmp ../p02-normal.csv evidence/replay.csv
python3 -B "$REVIEW/p02-check.py" . "$REVIEW/edge.csv" ../p02-export
python3 -B run.py replay "$REVIEW/edge.csv" --widths 16 --pane 12 --budget 3 --seed 0 --percentiles 75
```

All seven project tests passed. The full study returned 24 seeds, three budgets and zero missing estimates. From fresh trace rows I independently reconstructed every target nearest-rank statistic, checked each estimate is present in the claimed suffix and checked its interval-of-ties rank loss. All 515,808 rows passed. Re-aggregating by workload and whole seed gave a primary ratio of 0.708944542302537, with a 4,000-draw paired interval [0.6772829688340958, 0.740477457222861]. Source values were supplied by the public preregistered generator; my sorting, tie, rank and confidence calculations were separate from project scoring. The independently recreated run has SHA-256 c25745997de87f6a89534fc1e2dce2cfa3200ec0bd275c17131d7f6ae2c7ce06 for summary.json, a70d76eaa6f55a3155a6de9ef2935bb4f54193e0134c700caea0dfb37a4c5a0a for metrics.csv and ca907ffa83eb404c2499b8cf502eab2aff9200af4257b6db06d69a191082bbf4 for resources.csv.

The three estimators share arrival traces, query schedules, nominal slot budget and runner. Method-specific randomness is paired by input trace and seed. The pooled vs. stratified difference concerns samples allocated within temporal strata, whereas the periodic phase reuses one offset. Complete subpane expiry and timestamp filtering retain data for later window expansion. A separate audit measured occupancy directly as the sum of block slot lengths after 18,693 appends across three methods, five configurations and many contractions/expansions. Counters matched, declared caps held, and expired indices never contributed to the tested suffixes. Distribution of slots between extra block objects differs by method; the README discloses metadata and sorting scratch. Only two registered query positions have aligned boundaries, and the authors correctly avoid a causal inference from that split.

## Core finding

**Medium, custom pooled quantile at exact crossing.** Use the 20 measurements in P02-beta/edge.csv and the last replay command above. At end 20 and width 16, the pooled row reports exact 760, estimate 800, rank error 0.0625. The retained (value, weight) pairs are (261,8/3), (469,8/3), (700,4), (760,8/3), (800,4). The cumulative mass at 760 is exactly 12 out of 16 (75%), so the first sample attaining p75 is 760; the correct estimator has zero rank error on this example. Binary floating-point addition in gauge.py/quantiles misses equality and advances to 800. Compare weights in common integer units or by exact rational arithmetic; a broad epsilon can misclassify near-but-genuine differences. The registered power-of-two capacity controls give exactly representable partial-pane weights at the measured scales, and the headline finding remains supported. P02 owner to fix, retain the concrete public replay regression and return for independent recheck.

Arasu and Manku motivate suffix rank error and bounded memory. Babcock, Datar and Motwani provide moving-window sampling context and a stronger chain-sampling comparator than the present pane reservoir. Vitter provides the uniform reservoir selection rule used independently in each pool. None of these comparisons licenses a worst-case guarantee for the observed synthetic improvement. [Arasu and Manku](https://cs.emory.edu/~cheung/Courses/584/Syllabus/papers/SlidingWindows/2004-Arasu-appr-count%2Bquantile.pdf) · [Babcock et al.](https://www.cs.emory.edu/~cheung/Courses/584/Syllabus/papers/SlidingWindows/2002-Sampling-in-moving-window.pdf) · [Vitter](https://ittc.ku.edu/~jsv/Papers/Vit85.Reservoir.pdf)
