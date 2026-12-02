# P04 independent reproduction review

Reviewer: independent reproduction and counterexample reviewer, agent `/root/reproduce`. Snapshot: `7908993f516569728601acf819a6b6806ee8e62b`. I used a private copy of the extracted snapshot and ran the following from its project root. Python was CPython 3.12.14 on Linux.

## Commands and evidence

```sh
python -B -m unittest -v
python paired_queue.py run examples/quick.json quick-run
python paired_queue.py replay examples/quick.json primary 701 0 > replay
python paired_queue.py replay examples/quick.json primary 701 0 --stream independent-b > replay-b
python paired_queue.py run examples/study.json full-run
diff -r full-run evidence/study
python oracle.py full-run > exact.csv
cmp exact.csv evidence/oracle.csv
sha256sum full-run/raw.csv full-run/summary.json exact.csv
```

All nine tests passed with NumPy 2.3.5 and SciPy 1.17.0. All four full study files and the oracle CSV matched byte for byte. The 5,760 raw rows had SHA-256 `e9e65fc812427a19dff3e4f739e34c856327959a27a974e8a692723b77cb5b0a`; summary `191084ed338fad94b78add3bfd5b012ece6725ab9bfaa92418a16a45d64f1276`; exact CSV `41bcefcd0b7a00497bfb7a430fde47db5ad1e0438d79a536cda083da360865b8`. Direct means across 160 replay rows were 4.96072813210303 and 0.3495436855987729 in the common arm and 1.1243049164447827 for independent B, exactly the corresponding raw values. The primary common saving was 9.5052585 and its ratio 1.636 (1.473–1.805). For the no-gain boundary the ratio was 0.960 (0.798–1.145). Seven of eight pointwise exponential-arm mean intervals contained the oracle. The common overload estimate was 2.5623 MC SEs above the oracle.

## New independent oracle calculation

I constructed a dense pre-arrival transition matrix in a separate NumPy harness (`OPENBLAS_NUM_THREADS=1 python -B`). Starting from occupancy i immediately before an arrival, mass starts at i+1. The matrix entry at destination j>0 multiplies the probability of all required deaths down to j by λ/(λ+min(j,c)). At j=0 all remaining mass stops. I advanced the initial empty distribution by matrix multiplication and accumulated its dot product with max(n−c+1,0)/c at each of N arrivals. This computes an explicit row per initial state, independently of the project's single carry per level in the probability vector. All eight exponential marginal means matched within 2.2×10⁻¹⁴. Primary exact means were 10.9524310747244 and 1.53638767223285. For a new finite overload N=9, c=4, λ=5.5 both programs gave 0.120994470969228. The N=c=24 boundary gave exactly zero. The matrix check assumes exponential times and leaves the lognormal condition simulation-only.

**Decision.** Approve reproduction of the reported simulation and conditional analytical comparisons. No finding requires an owner, fix or retest.
