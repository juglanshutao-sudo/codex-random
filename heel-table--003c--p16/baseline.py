"""A reproducible, independent wall-sided comparison, valid before a corner crosses."""
from math import radians, sin, tan
from hydrostatics import solve

RECTANGLE = [(-2, 0), (2, 0), (2, 2), (-2, 2)]


def check():
    # Breadth 4, upright draft 0.8, KG 0.95; both ends of each waterline lie on the sides.
    breadth, draft, kg = 4, 0.8, 0.95
    target = breadth * draft
    bm = breadth ** 2 / (12 * draft)
    max_error = max_residual = max_mirror = 0
    for angle in range(-20, 21):
        phi = radians(angle)
        theory = (draft / 2 + bm - kg + bm * tan(phi) ** 2 / 2) * sin(phi)
        sample = solve(RECTANGLE, target, (0, kg), angle)
        mirror = solve(RECTANGLE, target, (0, kg), -angle)
        max_error = max(max_error, abs(sample.gz - theory))
        max_residual = max(max_residual, abs(sample.area - target))
        max_mirror = max(max_mirror, abs(sample.gz + mirror.gz))
    print(f"41 angles, -20..20 deg; target {target} m²")
    print(f"max |GZ - wall-sided solution| = {max_error:.4g} m")
    print(f"max |A - target| = {max_residual:.4g} m²")
    print(f"max |GZ(phi) + GZ(-phi)| = {max_mirror:.4g} m")
    if max(max_error, max_residual, max_mirror) >= 1e-9:
        raise SystemExit("Comparison exceeded 1e-9 threshold")


if __name__ == "__main__":
    check()
