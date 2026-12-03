"""Point-pair spike. Same ridge, two independent in-plane coordinate frames."""
from math import dist, hypot, sqrt

# z_A = 3x/4 ; z_B = y/2. Along their common line y=3x/2.
p, q = (0, 0, 0), (1200, 1800, 900)
a = ((0, 0), (1200 * hypot(1, .75), 1800))
b = ((0, 0), (1200, 1800 * hypot(1, .5)))
for name, length in [('plan', dist(p[:2], q[:2])), ('space', dist(p, q)),
                     ('A flattened', dist(*a)), ('B flattened', dist(*b))]:
    print(f'{name:12} {length:.9f} mm')
assert abs(dist(*a) - dist(*b)) < 1e-9
assert abs(dist(p, q) - dist(*a)) < 1e-9
