"""V0 feasibility probe: compare exact moments with an independent library."""
import numpy as np
from stencil import inspect

x = [0.375, 0.5, 0.75]
y = [v*v for v in x]
r = inspect(x, 0.5, y, 1e-7)
oracle = float(np.gradient(y, x)[1])
print(f"nodes={x}, weights={r['exact_weights']}, moments={r['exact_moments']}")
print(f"quadratic={r['estimate']}, numpy_gradient={oracle}, chord={(y[2]-y[0])/(x[2]-x[0])}")
assert r["exact_moments"] == ["0","1","0"] and abs(r["estimate"]-oracle) < 2e-15 and oracle == 1
