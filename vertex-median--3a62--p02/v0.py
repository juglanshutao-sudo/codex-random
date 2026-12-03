"""Check the vertex directional derivative without the iterative solver."""
import json
from math import hypot, sqrt
from pathlib import Path

folder = Path(__file__).parent / "examples"
for name in ("escape", "vertex"):
    sample = json.loads((folder / f"{name}.json").read_text())
    a = sample["points"][0][2]
    dx = 1e-6
    def cost(x):
        return sum(w * hypot(x-p, q) for p, q, w in sample["points"])
    derivative = a - 4 / sqrt(5)
    observed = (cost(dx) - cost(0)) / dx
    assert abs(observed - derivative) < 1e-6
    print(f"{name}: weight={a} +x slope={derivative:.9f} forward difference={observed:.9f}")
