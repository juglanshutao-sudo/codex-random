"""Feasibility probe. Solve the rounded problem with an independent 70-digit oracle."""
import json
import mpmath as mp
import numpy as np
from scipy.linalg import lu_factor, lu_solve

A = np.array([[1.1, 1.0], [1.0, 1.0]])
b = np.array([2.1, 2.0000001])
factors = lu_factor(A.astype(np.float32))
x0 = lu_solve(factors, b.astype(np.float32))
r = b - A @ x0.astype(np.float64)
dx = lu_solve(factors, r.astype(np.float32))
x1 = x0.astype(np.float64) + dx
with mp.workdps(70):
    oracle = mp.lu_solve(mp.matrix(A.tolist()), mp.matrix(b.tolist()))
    errors = [float(mp.norm(mp.matrix(x.tolist()) - oracle, mp.inf)) for x in [x0, x1]]
assert factors[0].dtype == dx.dtype == np.float32
assert r.dtype == x1.dtype == np.float64 and errors[1] < errors[0] / 100
print(json.dumps(dict(factor=str(factors[0].dtype), correction=str(dx.dtype),
                      residual=str(r.dtype), absolute_forward_errors=errors), indent=2))
