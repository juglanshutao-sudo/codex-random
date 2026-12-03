"""Run from any directory against the adjacent release; times are descriptive."""
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from orbit import run
from tag import Cursor

test = run({"initial": "1", "program": ["11"]}, 24_000, 24_001)
samples = []
for _ in range(3):
    c = Cursor(test)
    c.go(24_000)
    start = perf_counter()
    for _ in range(20):
        c.go(c.time - 1)
    samples.append(perf_counter() - start)
    assert c.time == 23_980 and "23981 bits" in c.row()
print("Growth case 24,000 to 23,980. Seconds:", samples, "median", median(samples))
