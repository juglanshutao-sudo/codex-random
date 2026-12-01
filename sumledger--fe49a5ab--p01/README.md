# SumLedger

SumLedger tests how rearranging identical binary64 measurements changes their sum. On 32 shuffles of the cancellation sandwich, the adjacent-pair tree and sequential loop each missed the correctly rounded answer on all 32. A single Neumaier correction recovered it on every shuffle, yet failed on 23 of 36 orders of a five-term vector with two scales of cancellation.

## Reproduce the experiment

Run these commands from this directory with CPython 3.12.14 (the version used for the stored sweep). The experiment uses the standard library and no network access.

```sh
python -m unittest -v
python sumledger.py inspect nested
python sumledger.py inspect sandwich --order shuffle_07 --scale -500
python sumledger.py run /tmp/sumledger-results
cmp /tmp/sumledger-results/trials.csv evidence/trials.csv
cmp /tmp/sumledger-results/summary.json evidence/summary.json
```

The inspect command prints the ordered binary64 inputs and each method's answer in hexadecimal. The run command writes two files under the chosen directory, replacing files of the same names. The raw CSV records exact rational truth, exact absolute error, condition number and rounded result for each trial. The JSON gives per-group output diversity and hypothesis decisions.

## Findings

Each cell gives the number of correctly rounded results out of 36 orders at scale 1. Each row uses one fixed multiset. The four fixed orders and 32 shuffles can produce repeated value sequences. These are order trials, not independent samples of real workloads.

| Vector | Sequential | Pairwise | Kahan | Neumaier | math.fsum |
|---|---:|---:|---:|---:|---:|
| Moderate integers | 36 | 36 | 36 | 36 | 36 |
| Positive mixed magnitudes | 36 | 36 | 32 | 36 | 36 |
| Repeated sandwich | 2 | 2 | 2 | 36 | 36 |
| Exact zero | 19 | 31 | 12 | 36 | 36 |
| Nested cancellation | 3 | 5 | 3 | 13 | 36 |

**H1 received support** on the registered sandwich. Neumaier was correct on 36/36 orders and sequential addition on 2/36. **H2 was refuted** on the 32 shuffled orders. Pairwise and sequential tied at zero correct, despite producing five and six distinct outputs respectively across the full 36 orders. **H3 received support** across the 1,800 comparisons to their unscaled counterparts. Common power-of-two scaling preserved every correct-rounding flag under the tested exponent range.

Absolute error compares a returned binary64 number to exact rational truth. A positive-vector sum halfway between two representable results has absolute error 64 at scale 1 even when it rounds correctly. Its condition number is 1. For the nontrivial zero sum the condition number is infinite. Distinct output counts collapse signed zeros and report only the observed order sensitivity. For this input family, math.fsum achieved the rounded oracle result on all trials. This is finite experimental evidence.

[Fixed protocol and assumptions](docs/protocol.md) · [Inspected sources and gaps](docs/references.md) · [Iteration evidence](docs/iterations.md) · [Raw trials](evidence/trials.csv) · [Results](evidence/summary.json)

### Exhaustive five-term control

The supplementary command `python sumledger.py nested-orders` emits one row per distinct ordering of the five nested-cancellation operands. Each result is an exact hexadecimal binary64 value. Across all 120 permutations, sequential, pairwise, Kahan, Neumaier and fsum recover 1 in 16, 24, 16, 56 and 120 cases respectively. On the original order, Neumaier's correction first retains the intermediate term 2⁵⁴. Adding the local residual 1 to that correction itself rounds away 1. Later cancellation can remove the large terms without recovering the lost unit. The last trace column shows the first affected prefix.

[All permutations](evidence/nested-orders.csv) · [Original-order accumulator trace](evidence/nested-trace.txt)

The common power-of-two scale comparison checks expected covariance while operands and intermediate results stay in the normal range. The study did not exercise underflow, overflow or hardware rounding-mode changes.
