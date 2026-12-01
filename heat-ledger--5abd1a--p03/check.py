"""Check the implicit linear residual directly, the explicit stencil and run reproducibility."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
from heat import make_step

n = 12
u = [0.0] + [((i*7) % 11) - 4.5 for i in range(1, n)] + [0.0]
for r in (1e-4, .5, 2, 100):
    v = make_step("BE", n, r)(u.copy())
    residual = max(abs((1+2*r)*v[i] - r*(v[i-1]+v[i+1])-u[i]) for i in range(1, n))
    assert residual < 1e-12 and v[0] == v[-1] == 0
v = make_step("FE", 4, .5)([0, 0, 1, 0, 0])
assert v == [0, .5, 0, .5, 0]
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([sys.executable, "-B", "experiment.py", "--out", tmp], check=True, stdout=subprocess.DEVNULL)
    for name, count in (("sweep.csv", 108), ("budget.csv", 12)):
        path = Path(tmp, name)
        with path.open() as handle:
            rows = list(csv.DictReader(handle))
        assert len(rows) == count
        with Path("data", name).open() as handle:
            published = list(csv.DictReader(handle))
        assert len(published) == len(rows)
        # Allow different libm / floating-point evaluation across Python builds.
        for row, expected in zip(rows, published):
            for key, value in row.items():
                if key in ("method", "budget"):
                    assert value == expected[key]
                else:
                    from math import isclose
                    assert isclose(float(value), float(expected[key]), rel_tol=1e-10, abs_tol=1e-13), (name, key, value)
print("PASS: stencil, four implicit residuals, endpoints and 120 published experiment rows")
