"""Independently compare the tile allocator with SciPy's rectangular assignment."""
import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[1]
# Matrices act on column vectors, as in Björn Ottosson's D65 reference.
M1 = np.array([[.4122214708, .5363325363, .0514459929],
               [.2119034982, .6806995451, .1073969566],
               [.0883024619, .2817188376, .6299787005]])
M2 = np.array([[.2104542553, .7936177850, -.0040720468],
               [1.9779984951, -2.4285922050, .4505937099],
               [.0259040371, .7827717662, -.8086757660]])


def oklab(rgb):
    s = np.asarray(rgb, dtype=float) / 255
    linear = np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)
    return np.cbrt(linear @ M1.T) @ M2.T


def main():
    rng = np.random.default_rng(1187)
    cases = []
    for k in range(600):
        n = int(rng.integers(1, 80))
        rgb = rng.integers(0, 256, (n, 3)).tolist()
        caps = rng.integers(0, max(2, n // (8 if k % 2 else 3)), 10).tolist()
        if k % 4 == 0:
            caps[k % 10] = None
        cases.append(dict(rgb=rgb, caps=caps))
    runner = """const engine=require('./src/allocation.js');
const cases=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const plans=cases.map(c=>engine.solve(c.rgb.flat(),c.caps).cells);
console.log(JSON.stringify({palette:engine.PALETTE.map(p=>p.hex),plans}));"""
    raw = subprocess.check_output(["node", "-e", runner], cwd=ROOT, text=True, input=json.dumps(cases))
    data = json.loads(raw)
    palette = oklab([[int(h[i:i+2], 16) for i in (1, 3, 5)] for h in data["palette"]])
    for i, (case, assignment) in enumerate(zip(cases, data["plans"], strict=True)):
        lab = oklab(case["rgb"])
        n = len(lab)
        caps = np.array([n if cap is None else cap for cap in case["caps"]])
        missing = max(0, int(n - caps.sum()))
        physical_tiles = np.repeat(np.arange(11), np.append(caps, missing))
        costs = np.rint(1e12 * ((lab[:, None] - palette) ** 2).sum(axis=2)).astype(np.int64)
        costs = np.column_stack((costs, np.full(n, 2_000_000_000_000, dtype=np.int64)))
        rows, slots = linear_sum_assignment(costs[:, physical_tiles])
        actual = np.asarray([10 if x == -1 else x for x in assignment])
        counts = np.bincount(actual, minlength=11)
        assert np.all(counts[:10] <= caps) and counts[10] == missing, i
        assert costs[rows, physical_tiles[slots]].sum() == costs[np.arange(n), actual].sum(), i
    print("PASS 600 seeded plans agree with independent SciPy assignment; all stock and gap counts hold.")


if __name__ == "__main__":
    main()
