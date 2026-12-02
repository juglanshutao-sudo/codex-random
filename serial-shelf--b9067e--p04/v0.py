"""Run the hand-counted sparse-label counterexample before the formal grid."""
from collections import Counter
from itertools import combinations
from math import comb

labels = [2, 5, 9]
draws = list(combinations(labels, 2))
counts = Counter(max(sample) for sample in draws)
rank_counts = {value: comb(rank - 1, 1)
               for rank, value in enumerate(labels, start=1) if rank >= 2}
wrong_total = sum(comb(value - 1, 1) for value in labels[1:])
assert counts == rank_counts == {5: 1, 9: 2}
assert len(draws) == 3 and max(labels) == 9 and wrong_total != len(draws)
print("eligible_count=3 label_endpoint=9")
for sample in draws:
    print(f"sample={sample} maximum={max(sample)}")
print(f"rank_weights={rank_counts} denominator={len(draws)}")
print(f"label_as_rank_weights_on_support={wrong_total}/3 (invalid)")
