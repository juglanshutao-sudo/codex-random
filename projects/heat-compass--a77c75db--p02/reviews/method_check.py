"""Check four solvers using dense physical-space operators and audit order columns."""
import csv
import math
from pathlib import Path
import sys
import numpy as np
from scipy.linalg import dft, expm, solve

sys.path.insert(0, str(Path.cwd()))
from heat_compass import METHODS, advance

rng = np.random.default_rng(3240102)
max_err = {m: 0.0 for m in METHODS}
for n in (7, 8):
    eye = np.eye(n)
    grid = np.eye(n*n)
    # Explicit periodic nearest-neighbor adjacency.
    lap = -2*eye
    for j in range(n):
        for offset in (-1,1):
            lap[j, (j+offset)%n] = 1
    finite_diff = np.kron(eye, lap) + np.kron(lap, eye)
    k = np.arange(n)
    k = np.minimum(k, n-k)
    fourier = dft(n, scale="sqrtn")
    continuum_1d = np.real(fourier.conj().T @ np.diag(-(2*np.pi*k/n)**2) @ fourier)
    continuum = np.kron(eye, continuum_1d) + np.kron(continuum_1d, eye)
    field = rng.normal(size=(n, n))
    for r in (1/11,.26):
        for m in METHODS:
            if m == "fd-forward":
                op = np.linalg.matrix_power(grid + r*finite_diff, 7)
            elif m == "fd-exact-time":
                op = expm(7*r*finite_diff)
            else:
                generator = finite_diff if m == "fd-backward" else continuum
                op = np.linalg.matrix_power(solve(grid-r*generator,grid), 7)
            expect = (op @ field.ravel()).reshape(n,n)
            got, _ = advance(field, m, r, 7)
            error = np.max(abs(got-expect)).item()
            max_err[m] = max(max_err[m], error)
assert max(max_err.values()) < 1e-12
print("dense operator comparisons", 16, "maximum pointwise errors", max_err)

worst = 0
total = 0
for file in ("convergence","equal_radius"):
    previous = {}
    with open(f"results/{file}.csv") as f:
        for row in csv.DictReader(f):
            key = row["field"], row["method"], row["ratio"]
            error = float(row["relative_rms"])
            if key in previous:
                discrepancy = abs(float(row["order"])-math.log2(previous[key]/error))
                worst = max(worst,discrepancy)
                total += 1
            else:
                assert row["order"] == ""
            previous[key] = error
print("adjacent-grid orders independently re-derived", total, "max discrepancy", worst)
assert worst < 1e-12

# Negative control on the independent acceptance entry, in a temporary copy only.
import tempfile
from verify import validate
root = Path(__file__).parent
with tempfile.TemporaryDirectory(dir=root) as tmp:
    folder = Path(tmp)
    for filename in ("convergence.csv","equal_radius.csv","stability.csv"):
        (folder/filename).write_bytes((Path("results")/filename).read_bytes())
    path = folder/"convergence.csv"
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    target = next(row for row in rows if row["method"]=="fd-backward" and row["n"]=="48")
    target["order"] = "99"
    with path.open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    try:
        validate(folder)
    except ValueError as error:
        print("validator rejected intentionally corrupted order", error)
    else:
        print("validator accepted intentionally corrupted fd-backward N=48 order=99")
