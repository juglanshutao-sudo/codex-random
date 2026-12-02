# P01 · Method and implementation review

Reviewer `/root/p05`, independent of P01 design and code. Frozen V1 tree `346ca54ba353a502aff794b07a98b7b34947b911`, CPython 3.12.14, Linux. Read `renewal.py`, the registered protocol, README, raw replicates and summary.

The simulator selects the initial interval with probability proportional to duration and samples its age uniformly among lattice ticks. New intervals use the event-index law. The persistence kernel preserves that law, so the length-biased initial state remains appropriate. The four methods run on the same simulated windows. The oracle requires an unobserved containing interval and the README explicitly identifies this difference. The two endpoint conventions are consistent with the respective exposure and inclusion counts.

Independent check, run with `python -B -` in the frozen project. For the mixed iid model I enumerated every possible containing interval and each integer age with probability p(d)/mean. Starting at its right edge I recursively enumerated future gaps through W. I included an event at zero only at age zero. I compared the entire resulting law to `signature_law`, computed intensity from nonzero ticks, and formed the weighted complete-interval ratio from the law.

|W|Distinct signatures|Probability mass|Reciprocal intensity|Corrected mean|
|---:|---:|---:|---:|---:|
|8|34|1|23/4|3|
|16|242|1|23/4|23/4|

A second `python -B -` check grouped `evidence/replicates.csv` by model and width. For each method, Python statistics.mean and stdev matched the corresponding summary within 1e-12 in all 36 rows from 3,600 replications. Reproduce the data with `python renewal.py study --out NEW_DIRECTORY`. No method-blocking issue found. Evidence supports the prespecified finite simulated conditions and stationary sampling assumptions.
