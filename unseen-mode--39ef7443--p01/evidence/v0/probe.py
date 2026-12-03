"""Run from the project root: python -m evidence.v0.probe"""
import json
from study import grid, trial, truths

for cell in [c for c in grid() if c.id in (46, 54) or
             (c.d == 2 and c.p == .1 and c.q == .0001 and c.n == 256)]:
    for row in trial(cell, 0, 3901):
        print(json.dumps({"truth": truths(cell), **row}, allow_nan=False))
