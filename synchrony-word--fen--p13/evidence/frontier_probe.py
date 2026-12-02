"""Measure inverse-search allocations, excluding machine/certificate storage."""
from pathlib import Path
import sys
import tracemalloc

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from machine import Machine
from verify import inverse_distance

states = tuple(str(i) for i in range(50_000))
machine = Machine.parse({"states": list(states), "alphabet": ["x"],
                         "transitions": {s: {"x": "0"} for s in states}})
tracemalloc.start()
distance = inverse_distance(machine, 1)
_, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
assert distance is None
print(f"states={len(states)} budget=1 distance={distance} peak_traced_bytes={peak}")
