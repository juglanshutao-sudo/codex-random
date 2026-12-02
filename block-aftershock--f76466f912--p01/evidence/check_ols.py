"""Independent numeric check: observation-level dummy design, SVD pseudoinverse."""
from itertools import combinations
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from aftershock import audit, exchange, load_design

bridge = load_design(ROOT / "examples/bridge.json")
fano = load_design(ROOT / "examples/fano.json")
cases = [bridge, (bridge[0], exchange(bridge[1], ("B2", "C", "B5", "E"))), fano,
         (tuple("ABCD"), {"a": ("A", "B"), "b": ("A", "B", "D"), "c": ("C",)})]
rng = np.random.default_rng(1550)
for _ in range(20):
    t = tuple("ABCDE")
    blocks = {str(i): tuple(rng.choice(t, size=rng.integers(1, 5), replace=False)) for i in range(5)}
    cases.append((t, blocks))

count = 0
largest = 0
for t, blocks in cases:
    for case in audit(t, blocks, (t[0], t[1]))["cases"]:
        live = [b for b in blocks if b != case["lost"]]
        rows = [(x, b) for b in live for x in blocks[b]]
        X = np.array([[float(y == x) for y in t] + [float(c == b) for c in live]
                      for x, b in rows])
        pinv = np.linalg.pinv(X)
        for row, (i, j) in zip(case["pairs"], combinations(range(len(t)), 2)):
            contrast = np.zeros(X.shape[1])
            contrast[i], contrast[j] = 1, -1
            weights = contrast @ pinv
            estimated = row["variance_factor"]
            possible = np.allclose(weights @ X, contrast, atol=1e-9)
            assert possible == (estimated is not None), (row, possible)
            if possible:
                error = abs(float(estimated) - weights @ weights)
                largest = max(largest, error)
                assert error < 1e-9, (row, error)
            count += 1
print(f"{len(cases)} designs; {count} pair-by-scenario checks; maximum absolute error {largest:.2g}")
