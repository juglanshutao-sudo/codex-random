"""Minimal wrap/alias experiment with hand-derived expected order."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from queues import Calendar, Work

w = Work()
queue = Calendar(4, 2, work=w)
times = [81, 0, 8, 0, 2, 80]
for sequence, tick in enumerate(times):
    queue.push((tick, sequence))
popped = [queue.pop() for _ in times]
expected = [(0, 1), (0, 3), (2, 4), (8, 2), (80, 5), (81, 0)]
assert popped == expected and w.fallback_pops > 0
print("input", times, "width=2 bins=4")
print("actual and expected", popped)
print(w)
