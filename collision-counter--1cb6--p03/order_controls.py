"""Post-review 2×2 order control at the registered width and depth."""
import csv
import sys
from collections import Counter
from itertools import chain

from study import FREQUENCIES, SEEDS, Sketch, bucket_map


def contrasts():
    counts = Counter()
    tiers = (range(80), range(80, 112), range(112, 128))
    for seed in SEEDS:
        buckets = bucket_map(seed, 32)
        estimates = {}
        for reverse_tiers in (False, True):
            for reverse_keys in (False, True):
                sketch = Sketch(32, 3, True)
                groups = tiers[::-1] if reverse_tiers else tiers
                key_order = chain.from_iterable(g[::-1] if reverse_keys else g for g in groups)
                for key in key_order:
                    for _ in range(FREQUENCIES[key]):
                        sketch.update(buckets[key])
                estimates[reverse_tiers, reverse_keys] = [sketch.query(b) for b in buckets]
        for variant in ((True, False), (False, True), (True, True)):
            counts[variant] += sum(x != y for x, y in zip(estimates[False, False], estimates[variant]))
    total = len(SEEDS) * len(FREQUENCIES)
    return [(int(t), int(k), c, total, c / total) for (t, k), c in counts.items()]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("reverse_tiers", "reverse_within_tier", "changed_keys", "pairs", "fraction"))
    writer.writerows(contrasts())
