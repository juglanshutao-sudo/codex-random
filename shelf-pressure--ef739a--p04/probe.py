"""V0: enumerate masks for a single two-bin candidate; no search tuning."""
from itertools import combinations

items = [6, 5, 3, 2, 2, 2]
for first in combinations(range(len(items)), 3):
    second = [i for i in range(len(items)) if i not in first]
    if sum(items[i] for i in first) == sum(items[i] for i in second) == 10:
        print("capacity=10 items=", items, "optimum=2 volume=20")
        print("witness=", first, second)
        break
else:
    raise SystemExit("failed")
