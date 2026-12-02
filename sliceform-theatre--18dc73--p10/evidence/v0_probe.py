"""Hand construction. A falls below z=0, B sits above it and moves down."""
import math

for x, expected in [(0, 30), (24, 24), (40, 0)]:
    z = 30 * math.sqrt(1 - (x / 40)**2)
    assert math.isclose(z, expected, abs_tol=1e-10)
    print(f"Ellipsoid x={x:2}: central +/- height {z:.1f} mm, hand {expected}")
for name, moving in [('opposite', (0, 12)), ('same-end', (-12, 0))]:
    at = [h for h in range(30, -1, -1) if min(0, moving[1]+h) > max(-12, moving[0]+h)]
    print(f"{name}: overlap offsets {at}")
    assert bool(at) == (name == 'same-end')
