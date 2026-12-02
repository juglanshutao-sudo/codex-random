"""Independent derivation via arc thickness at the reference and base circles."""
from math import cos, pi, radians, sin, tan

a = radians(20)
m = 1


def from_arcs(z, k, x=0, thinning=0):
    pitch_r = z * m / 2
    base_r = pitch_r * cos(a)
    ref_s = m * (pi / 2 + 2 * x * tan(a)) - thinning
    base_s = base_r * (ref_s / pitch_r + 2 * (tan(a) - a))
    return base_s + (k - 1) * 2 * pi * base_r / z


for z, k, kg in [(24, 3, 7.7165), (30, 4, 10.7526), (64, 8, 23.0373)]:
    actual = from_arcs(z, k)
    assert abs(actual - kg) <= 0.00005
    print(f"z={z} k={k} KG={kg:.4f} arcs={actual:.9f} |error|={abs(actual-kg):.9f} mm")
common = from_arcs(30, 4, .25, .1)
alias_x = .25 - .1 / (2 * m * tan(a))
for k in [3, 4, 5]:
    assert abs(from_arcs(30, k, .25, .1) - from_arcs(30, k, alias_x, 0)) < 1e-12
print(f"Equivalent at k=3,4,5: (x=0.25, thinning=0.1 mm) vs (x={alias_x:.9f}, thinning=0); W4={common:.9f} mm")
