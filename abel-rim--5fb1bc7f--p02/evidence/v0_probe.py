"""Independent two-annulus feasibility probe. Run from any working directory."""
import json
from math import sqrt

edges = (0.0, 0.5, 1.0)
rays = (0.25, 0.75)
true = (1.25, 0.4)
matrix = [[2 * (sqrt(max(hi**2 - b*b, 0)) - sqrt(max(lo**2 - b*b, 0)))
           for lo, hi in zip(edges, edges[1:])] for b in rays]
proj = [sum(a*x for a, x in zip(row, true)) for row in matrix]
outer = proj[1] / matrix[1][1]
inner = (proj[0] - matrix[0][1]*outer) / matrix[0][0]
err = max(abs(inner-true[0]), abs(outer-true[1]))
assert err < 1e-12
disk_error = max(abs(sum(row) - 2*sqrt(1-b*b)) for row,b in zip(matrix,rays))
assert disk_error < 1e-12
print(json.dumps(dict(rays=rays, chord=matrix, observed=proj, recovered=[inner,outer],
                      max_abs_error=err, uniform_disk_abs_error=disk_error), indent=2))
