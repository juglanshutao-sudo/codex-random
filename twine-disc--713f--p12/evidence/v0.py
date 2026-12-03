"""A deliberately asymmetric paper test, independent of the finished drawings."""
import json
import math
from pathlib import Path

# Dot in the top-right quadrant, in x,y relative to the centre.
dot = (11., -7.)
# A face-to-face artwork transferred to body coordinates across the horizontal axis.
mounted = (dot[0], -dot[1])
half_turn = (mounted[0], mounted[1] * math.cos(math.pi))
wrong_mount = (-dot[0], -dot[1])
wrong_view = (-wrong_mount[0], wrong_mount[1])  # diagnostic below uses explicit rotation
# A book-style turn reverses x instead of y on the mounting table.
book_mount = (-dot[0], dot[1])
book_view = (book_mount[0], -book_mount[1])
def front_fraction(centre, window):
    n = 1024
    return sum(math.cos(centre + ((i+.5)/n-.5)*window)>0 for i in range(n))/n
assert math.dist(half_turn, dot) < 1e-9
assert math.dist(book_view, dot) > 20
report = {"target_mm": dot, "correct_half_turn_mm": half_turn, "wrong_book_turn_mm": book_view,
          "wrong_distance_mm": round(math.dist(dot, book_view), 3),
          "front_fraction_short": [front_fraction(k*math.pi, .05) for k in (0,1)],
          "front_fraction_one_turn": [front_fraction(k*.73, 2*math.pi) for k in range(4)]}
print(json.dumps(report, indent=2))
