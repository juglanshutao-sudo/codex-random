"""Can a paper point be recovered from a ray without using its forward map?"""
from math import acos, atan2, cos, hypot, sin, sqrt
import json

R, D, H = 27, 255, 180

def reverse_path(px, py):
    radius, alpha = hypot(px, py), atan2(abs(px), py)
    lo = max(0, alpha - acos(R/radius))
    hi = min(alpha, acos(R/D))
    if hi < lo:
        raise ValueError("no common visible surface")
    for _ in range(48):
        phi = (lo+hi)/2
        eye_leg = hypot(R*sin(phi), D-R*cos(phi))
        page_leg = hypot(radius*sin(alpha-phi), radius*cos(alpha-phi)-R)
        if D*sin(phi)/eye_leg < radius*sin(alpha-phi)/page_leg:
            lo = phi
        else:
            hi = phi
    return ((1 if px >= 0 else -1)*R*sin(phi), R*cos(phi), H*page_leg/(page_leg+eye_leg))

def run():
    trials = []
    for phi, mz in [(0,32),(.3,20),(-.7,49),(1.15,8),(-1.30,60)]:
        nx, ny = sin(phi), cos(phi)
        mx, my = R*nx, R*ny
        # An eye ray at a specified side-wall contact, reflected into z=0.
        dx, dy, dz = mx, my-D, mz-H
        k = 2*(dx*nx+dy*ny)
        px, py = mx-mz/dz*(dx-k*nx), my-mz/dz*(dy-k*ny)
        inverse = reverse_path(px, py)
        residual = sqrt(sum((u-v)**2 for u,v in zip((mx,my,mz),inverse)))
        trials.append(dict(angle_rad=phi, height_mm=mz, sheet_xy_mm=[px,py], residual_mm=residual))
    return trials

if __name__ == "__main__":
    trials=run()
    print(json.dumps(trials, indent=2))
    assert max(t['residual_mm'] for t in trials) < 1e-8
