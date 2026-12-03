"""Physical mapping spike; one independent off-axis triangle under several pitches."""
import math

def turn(p, a):
    c, s = math.cos(a), math.sin(a)
    x, y = p
    return x*c-y*s, x*s+y*c

worst = 0
checks = 0
for n in (6, 11, 16):
    pitch = math.tau / n
    for i in range(n):
        angle = pitch*i
        for x, y in ((-7, 5), (8, -2), (3, 9)):
            ink = turn((-x, y-60), angle)
            u, v = turn(ink, -angle)
            worst = max(worst, math.dist((x,y), (-u,v+60)))
            checks += 1
        assert 79*math.sin(pitch/2) > .75
assert worst < 1e-10
print(f"V0: {checks} asymmetric point reconstructions; max error {worst:.3g} mm; half-pitch blocked for 6, 11, 16 cells")
