"""One reflected ray reaches the axial object plane of a triangular prism."""
import math

# The horizontal mirror is y=0. The camera lies at y=.5 and z=0.
p = (0.2, 0.5)
d = (0.3, -1.0)
hit_z = -p[1] / d[1]
hit_x = p[0] + hit_z * d[0]
end = (hit_x + (1-hit_z)*d[0], (1-hit_z)*(-d[1]))
unfolded = (p[0] + d[0], abs(p[1] + d[1]))
assert math.dist(end, unfolded) < 1e-12
print(f"mirror z={hit_z}, x={hit_x}; object XY={end}; unfolded XY={unfolded}")
