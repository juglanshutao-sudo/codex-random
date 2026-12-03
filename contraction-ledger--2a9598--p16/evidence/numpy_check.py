"""以 NumPy 为外部数值基准；另读真实链乘的路径说明。"""
from math import prod
from pathlib import Path
import json
import random
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ledger import compare

rng = random.Random(383)
for n in range(300):
    labels = ["".join(rng.choices("abcd", k=rng.randrange(4))) for _ in range(rng.randrange(1, 6))]
    used = sorted(set("".join(labels)))
    dims = {a: rng.randrange(4) for a in used}
    output = "".join(rng.sample(used, rng.randrange(len(used) + 1)))
    operands, arrays = [], []
    for term in labels:
        shape = [dims[a] for a in term]
        values = [rng.randrange(-3, 4) for _ in range(prod(shape))]
        arrays.append(np.array(values, dtype=np.int64).reshape(shape))
        operands.append({"shape": shape, "values": values})
    expr = ",".join(labels) + "->" + output
    expected = np.einsum(expr, *arrays, optimize=False)
    c = compare({"expression": expr, "operands": operands})
    assert c["result"]["values"] == expected.ravel().tolist(), (n, expr, dims)
    assert c["result"]["shape"] == list(expected.shape), (n, expr, dims)
print(f"NumPy {np.__version__} / seed 383 / 300 integer cases: equal values and shapes")
p = json.loads((ROOT / "examples/chain.json").read_text())
arrays = [np.array(t["values"]).reshape(t["shape"]) for t in p["operands"]]
path, report = np.einsum_path(p["expression"], *arrays, optimize="greedy")
print("chain", path)
print(report)
