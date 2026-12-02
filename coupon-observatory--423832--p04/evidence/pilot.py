"""Reconstruct the pre-registration feasibility calculation (separate seed and grid)."""
from collections import Counter
from random import Random
from statistics import mean

for tag, weights in [('uniform', [1] * 30), ('head', [50] + [1] * 29)]:
    rng = Random(723)
    errors = []
    for rep in range(18):
        sample = Counter(rng.choices(range(len(weights)), weights=weights, k=20))
        truth = sum(p for i, p in enumerate(weights) if not sample[i]) / sum(weights)
        gt = sum(c == 1 for c in sample.values()) / 20
        cover = 1 - len(sample) / len(weights)
        errors.append([truth, abs(truth - gt), abs(truth - cover)])
    print(tag, [round(mean(col), 4) for col in zip(*errors)])
