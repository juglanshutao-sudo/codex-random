"""Tangency using central differences of a separately constructed pitch curve."""
import json
import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geometry import contact


def point(t):
    r = 38 + 5 * (1 - math.cos(t))
    return (r * math.cos(t), r * math.sin(t))


def run():
    max_normal_residual = max_distance_error = radial_shortcut_error = 0
    for i in range(361):
        t = math.radians(i)
        p = point(t)
        r = math.hypot(*p)
        c = contact(t, r, 5 * math.sin(t), 5 * math.cos(t), 6)
        deriv = [(b - a) / 2e-5 for a, b in zip(point(t - 1e-5), point(t + 1e-5))]
        tangent = [v / math.hypot(*deriv) for v in deriv]
        delta = (c.cam_x - p[0], c.cam_y - p[1])
        max_normal_residual = max(max_normal_residual, abs(sum(x*y for x,y in zip(delta,tangent))))
        max_distance_error = max(max_distance_error, abs(math.hypot(*delta) - 6))
        radial_shortcut_error = max(radial_shortcut_error, abs(sum(-6*x/r*y for x,y in zip(p,tangent))))
    assert max_normal_residual < 1e-8 and max_distance_error < 1e-12
    assert radial_shortcut_error > 0.6
    # Synthetic local jet, r=20, r'=0, r''=-60: k=0.2/mm, roller=5 mm.
    c = contact(0, 20, 0, -60, 5)
    assert c.offset_factor == 0
    return dict(points=361, worst_tangent_projection_mm=max_normal_residual,
                worst_offset_length_error_mm=max_distance_error,
                radial_subtraction_tangent_projection_mm=radial_shortcut_error,
                cusp_offset_factor=c.offset_factor)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
