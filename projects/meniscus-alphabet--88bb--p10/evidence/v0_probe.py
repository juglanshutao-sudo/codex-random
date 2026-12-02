"""First feasibility study, run from the project root with python -m evidence.v0_probe."""
from math import isclose
from capillary import rise_mm, sag_mm

liquid = (0.0728, 998.2, 9.80665)
for a in (0, 45, 90, 135, 180):
    print(f"r=0.5 mm, theta={a:3d} degrees, h={rise_mm(.5, a, *liquid):+8.3f} mm, wall={sag_mm(.5, a, 1):+.3f} mm")

h = rise_mm(.5, 45, *liquid)
assert isclose(rise_mm(.25, 45, *liquid), 2*h)
assert isclose(rise_mm(.5, 135, *liquid), -h)
assert rise_mm(.5, 90, *liquid) == sag_mm(.5, 90, 1) == 0
assert sag_mm(.5, 45, 0) == 0 and sag_mm(.5, 135, 1) < 0
print("Pass: radius ratio, wetting symmetry, flat interface, opposite curvature.")
