# P02 · Independent research, raw ranks and replay boundaries · gamma

**Verdict: findings to resolve.** The complete fixed-seed experiment supports its registered comparison. A documented custom replay setting returns an incorrect weighted quantile at an exact threshold.

Reviewed 2026-12-01 on Linux x86_64, CPython 3.12.14, independent numerical audit with NumPy 2.3.5. I used a clean archive of `342aaea6b1f7657dcc4d50d043e001e3a237d301:window-gauge--fadabdc2--p02` excluding docs/reviews. I inspected the protocol, generators, samplers, rank metric, paired inference and CLI. Archived evidence/study/metrics.csv SHA-256 is `a70d76eaa6f55a3155a6de9ef2935bb4f54193e0134c700caea0dfb37a4c5a0a`.

## Registered experiment

Ran `python3 -B verify.py` (seven tests plus spike, single-seed pilot and external CSV replay), then the full `python3 -B run.py study --out /tmp/fad-gamma/p02-rerun --trace` in the clean archive. All three archived study files matched byte-for-byte. From public seed labels I separately generated each synthetic stream, sorted each requested suffix, and checked the exact quantile, membership and tied-rank loss of every one of the 515,808 trace rows. Separate reductions of the primary rows and 4,000 whole-seed paired resamples yielded 0.02848853 stratified versus 0.04018443 pooled, ratio 0.7089445423, interval [0.67728297, 0.74047746]. These apply to both named ordered generators at the specified budget and do not predict performance on arbitrary measurement streams. The criterion concerns representative slots; separate block counts matter for memory accounting.

## Medium · Partial nonbinary weights advance past an exact percentile

Generate 40 numeric rows as follows, and replay them:

```python
import random
r = random.Random(0)
with open('values.csv', 'w') as f:
    print('value', file=f)
    for _ in range(40):
        print(r.randrange(100000), file=f)
```

`python3 -B run.py replay values.csv --widths 24 --every 1 --pane 9 --budget 3 --seed 0 --percentiles 76` reports pooled estimate 89651 at end 40. Sorted active values and their exact weights are 18316 (3), 26801 (4/3), 56907 (3), 73375 (3), 78892 (3), 80070 (4/3), 81050 (3), 83941 (4/3), 89651 (3), 92428 (3). Total mass is 25. Cumulative mass at 83941 is exactly 19, reaching 76%. Thus the documented weighted inverse CDF should select 83941. The CSV's actual rank error is 2/24 instead of 1/24. This uses a positive divisor of pane as specified. Rational rounding in gauge.py's floating-point sums/comparison changes the selected sample even though the recorded values themselves are small exact integers. Carry exact integer-scaled block weights (the common capacity and unit weights permit it), or compare rational masses exactly, and add this CLI regression. Registered pane/budget settings happen to have binary-exact weights.

## Sources

Vitter’s Algorithm R samples a uniform subset without replacement; it supports the within-pane comparator. Arasu and Manku’s count/quantile guarantees concern a different expiry model. Babcock, Datar and Motwani’s moving-window treatment discusses sequence-based windows and periodicity. The comparisons distinguish those earlier algorithms from the experiment and the synthetic ratio. [Vitter](https://ittc.ku.edu/~jsv/Papers/Vit85.Reservoir.pdf) · [Arasu and Manku](https://cs.emory.edu/~cheung/Courses/584/Syllabus/papers/SlidingWindows/2004-Arasu-appr-count%2Bquantile.pdf) · [Babcock et al.](https://www.cs.emory.edu/~cheung/Courses/584/Syllabus/papers/SlidingWindows/2002-Sampling-in-moving-window.pdf)
