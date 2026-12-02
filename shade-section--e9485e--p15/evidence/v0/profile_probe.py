"""V0: compare an infinite profile with rays hitting a finite horizontal ledge."""
import math

width, height, depth, gap = 2, 1.5, 1, .25
divisions = 240
print("azimuth_offset_deg,infinite_profile_m2,finite_grid_m2")
for offset in (0, 30, 60):
    en = math.cos(math.radians(offset))
    side = math.sin(math.radians(offset))
    vertical = math.tan(math.radians(45))
    profile = width * max(0, min(height, depth * vertical / en - gap))
    hits = 0
    for i in range(divisions):
        x = (i + .5) * width / divisions
        for j in range(divisions):
            z = (j + .5) * height / divisions
            t = (height + gap - z) / vertical
            hits += 0 <= t * en <= depth and 0 <= x + t * side <= width
    print(f"{offset},{profile:.6f},{hits * width * height / divisions**2:.6f}")
