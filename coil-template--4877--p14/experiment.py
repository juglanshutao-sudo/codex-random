"""V0 independent composite-Simpson length check across allowed ranges."""
import math
from geometry import Coil


def integrated(coil, theta):
    n = 8192
    h = theta / n
    values = (math.hypot(coil.initial + coil.pitch * i * h, coil.pitch)
              * (1 if i in (0, n) else 4 if i % 2 else 2) for i in range(n + 1))
    return math.fsum(values) * h / 3


if __name__ == "__main__":
    print("length_mm,t_mm,core_radius_mm,turns,simpson_mm,abs_error_mm")
    for length, thickness, mandrel in [(101.6, .15, .75), (150, .12, .6), (320, .20, 1),
                                      (1, .03, 50), (2000, .03, 0), (2000, 1, 0)]:
        c = Coil(length, thickness, mandrel)
        theta = c.angle()
        check = integrated(c, theta)
        print(f"{length},{thickness},{mandrel},{theta/math.tau:.9f},{check:.12f},{abs(check-length):.4g}")
        assert abs(check - length) < .0001
