"""Cross-check a chunk-independent cumulative refund against a per-cent oracle."""
from fractions import Fraction
from itertools import product

def targets(owed, total):
    weights = sum(owed)
    out = [total * x // weights for x in owed]
    for _ in range(total - sum(out)):
        i = max(range(len(out)), key=lambda j: (Fraction(owed[j], 1 + out[j]), -j))
        out[i] += 1
    return out

checks = 0
for owed in product(range(8), repeat=3):
    if not sum(owed):
        continue
    actual = [0] * len(owed)
    for t in range(sum(owed) + 1):
        assert targets(owed, t) == actual
        assert all(0 <= n <= cap for n, cap in zip(actual, owed))
        checks += 1
        if t < sum(owed):
            i = max(range(len(owed)), key=lambda j: (Fraction(owed[j], 1+actual[j]), -j))
            actual[i] += 1
print(f"{checks} cumulative credit targets matched a one-cent-at-a-time allocation and individual caps.")
