"""Run against either the V1 or current ruler.py and print comparable first-witness work."""
import json
import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ruler import solve

for order in range(1, 10):
    start = perf_counter()
    doc, trials = solve(order)
    print(json.dumps(dict(order=order, length=doc["length"], nodes=sum(n for _, n in trials),
                          trials=len(trials), seconds=round(perf_counter() - start, 6))))
