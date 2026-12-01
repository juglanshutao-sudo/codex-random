"""Check frozen HeatLedger solver and conclusions, independent direct matrix/mode evaluation."""
import csv
import io
import itertools
import math
import subprocess
import sys

import numpy as np

ref = sys.argv[1]
base = "heat-ledger--5abd1a--p03/"
def read(name):
    if ref == "working":
        return __import__("pathlib").Path(base, name).read_text()
    return subprocess.check_output(["git", "show", f"{ref}:{base}{name}"]).decode()

solver = {}
exec(compile(read("heat.py"), "heat.py", "exec"), solver)
resids = []
for n, r in itertools.product((4, 9, 15), (.125, .5, 2., 13.7)):
    lap = np.diag([-2.]*(n-1)) + np.diag([1.]*(n-2), 1) + np.diag([1.]*(n-2), -1)
    u = np.sin(np.arange(n-1)+.3)
    for meth, expected in (("FE", u + r*(lap @ u)), ("BE", np.linalg.solve(np.eye(n-1)-r*lap, u))):
        actual = solver["make_step"](meth,n,r)([0.]+u.tolist()+[0.])
        resids.append(max(abs(np.array(actual[1:-1])-expected)))
        assert actual[0] == actual[-1] == 0.
assert max(resids) < 1e-12
table = list(csv.DictReader(io.StringIO(read("data/budget.csv"))))
relative = []
for row in table:
    n, k = int(row["cells"]), int(row["steps"])
    r, t = float(row["r"]), float(row["time"])
    modes = np.array([1.,3.,n-1])
    # Laplacian eigenvalues from the cosine identity, independent of heat.laplace_rate.
    z = 2*r*(1-np.cos(np.pi*modes/n))
    a = 1-z if row["method"] == "FE" else 1/(1+z)
    weights = np.array([1., .25, .01])
    error = np.linalg.norm(weights*(a**k - np.exp(-t*(np.pi*modes)**2)))/np.linalg.norm(weights)
    relative.append(abs(error/float(row["pde_error"])-1))
assert max(relative) < 1e-8
sweep = list(csv.DictReader(io.StringIO(read("data/sweep.csv"))))
subset = [r for r in sweep if r["cells"] == "64" and r["mode"] == "3" and r["method"] == "BE" and float(r["r"]) in (.5,2.)]
ratio = float(subset[1]["pde_error"])/float(subset[0]["pde_error"])
print(f"24 matrix comparisons, max |delta|={max(resids):.3g}; 12 budget mode replays, max relative delta={max(relative):.3g}; H3 ratio={ratio:.8f}")
