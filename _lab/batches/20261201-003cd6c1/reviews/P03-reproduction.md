# Torus Seeds · independent reproduction and parameter counterexample

Reviewer `/root/review_reproduce`, batch 20261201-003cd6c1, 2026-12-02 UTC. I verified all 15 project files against their Git blob IDs under `a708ac8` and ran an isolated copy. CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8.

## Frozen run

```sh
python -B -m unittest -v
python -B experiment.py --output ../fresh
diff -rq results ../fresh
```

All seven tests passed. The four CSVs and the PNG matched the archive byte-for-byte. The 192 rows represent 32 paired seeds, three caps and two methods. The 12 summaries give four outcomes at each cap. The `attempted` column is the cost at which the metrics were evaluated. For instance, at seed 4100 and cap 8192 both rows show 2206, with 108 local and 116 global points at that cost. The global run reaches 125 at its own 8192 proposals. The `at_cap_count` comparison and the matched-cost comparison answer different questions.

## Changing the local retirement rule changes the sign of H2

I held the half-open periodic domain, radius 0.075, seeds 4100–4131, cap 8192 and matched-cost rule fixed. The local sampler exits after its active list is exhausted. Changing k changes both acceptance behavior and the stopping-cost distribution. A single extra level k=4 reverses the registered point-count contrast on these seeds. The values below use the project's sampler and a fresh reviewer calculation of paired counts and the 10,000-draw joint bootstrap.

| k | Actual local proposal range | Mean local minus matched-global count | Percentile 95% interval |
| ---: | ---: | ---: | ---: |
| 1 | 4–108 | −6.68750 | [−7.68750, −5.65625] |
| 4 | 495–596 | +1.93750 | [+0.68750, +3.15625] |
| 16 (registered) | 2013–2265 | −1.68750 | [−2.93750, −0.40625] |
| 32 | 3919–4573 | −1.78125 | [−3.18750, −0.50000] |

The full-budget global mean was 114.71875 in all four runs. This is an exploratory interaction with the changing matched-cost horizon. The four intervals are pointwise. A plot of cumulative accepted points at a shared sequence of intermediate costs could distinguish effects of proposal dynamics and retirement.

```python
from torus import sample
import numpy as np
for k in (1,4,16,32):
    diff, costs = [], []
    for seed in range(4100,4132):
        a = sample('bridson',seed,.075,8192,k)
        g = sample('global',seed,.075,8192,k)
        costs.append(a.attempts)
        diff.append(len(a.points)-len(g.at(a.attempts)))
    diff = np.array(diff)
    draws = np.random.default_rng(9270).integers(32,size=(10000,32))
    print(k,min(costs),max(costs),diff.mean(),
          np.quantile(diff[draws].mean(axis=1),[.025,.975]))
```

## One-point mathematical boundary

```sh
python -B experiment.py --radius .25 --caps 1 --k 1 --start-seed=-3 --seeds 2 --output ../edge
```

Each of the four rows contains exactly one point and empty minimum-pair fields. Its spectrum has unit power at every mode, so the angular coefficient should be zero. The reported low-mode means equal 1 and the angular CV is at most 7.86e−17. The continuous one-point hole radius is √2/2. Grid radii 0.702698003235 and 0.701305741226 satisfy the stated discretization bound of √2/128. Both methods agree exactly within each seed. These checks support the original finite-design results and quantify their sensitivity to k.
