"""Test the singularity using exact rational rays before constructing the chart."""
from fractions import Fraction as Q

f, n, c = Q(50), Q(8), Q(1, 40)
hyperfocal = f + f*f / (n*c)


def ray_diameter(s, u):
    """Trace both edges of the pupil to a sensor fixed for focus at s."""
    sensor = 1 / (1/f - 1/s)
    vergence = 1/f if u is None else 1/f - 1/u
    top = f/(2*n) * (1 - sensor * vergence)
    return 2 * abs(top)


for offset in [-1, 0, 1]:
    s = hyperfocal + offset
    diameter = ray_diameter(s, None)
    assert (diameter <= c) == (offset >= 0)
    print(f"focus {s} mm; infinity blur {float(diameter):.10f} mm; accepted={diameter <= c}")
assert ray_diameter(hyperfocal, hyperfocal/2) == c
print(f"At H = {hyperfocal} mm both H/2 and infinity have diameter {c} mm.")
