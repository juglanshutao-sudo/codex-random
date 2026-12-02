"""Measure explicit free-group word growth on the same two- and three-strand motifs."""
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from action import action, BudgetExceeded

print("python", sys.version.split()[0])
print("motif | repetitions | status or total letters | median ms (7 runs)")
for label, n, motif in (("alternating", 3, [1,-2]), ("twist", 2, [1,1])):
    for repeats in (2, 4, 6, 8, 10, 12, 16):
        times = []
        for _ in range(7):
            start = perf_counter()
            try:
                result = sum(map(len, action(n, motif * repeats)))
            except BudgetExceeded as exc:
                result = str(exc)
            times.append(1000 * (perf_counter() - start))
        print(f"{label} | {repeats} | {result} | {median(times):.3f}")
