"""Independent point-by-point oracle, in cm until the last operation."""
from itertools import product

mesh = [(0, 0, 0), (2, 0, 0), (0, 1, 0), (0, 0, 1)]
def observe(vertex):
    x, y, z = vertex
    # Child maps (x,y,z) to (3+x-y, x+y, 2z).
    u, v, w = 3+x-y, x+y, 2*z
    # Build rotates about Z, then translates by (1,2,0) cm.
    return (10*(1-v), 10*(2+u), 10*w)

tray = list(map(observe, mesh))
corners = list(map(observe, product((0, 2), (0, 1), (0, 1))))
assert tray == [(10,50,0), (-10,70,0), (0,40,0), (10,50,20)]
assert min(p[0] for p in corners) == -20
print("mesh world mm:", tray)
print("lower X: mesh -10 mm, transformed box corners -20 mm")
print("on a bed beginning at -10 mm: referenced mesh fits, box-corner shortcut fails")
