"""Counterexample: the centre sample and the interior critical value disagree."""
import json
from fractions import Fraction

# f(x,y) = a + (b-a)x + (d-a)y + kxy
a, b, c, d = 12, -5, 1, -5
k = a - b + c - d
xc = Fraction(a - d, k)
yc = Fraction(a - b, k)
f = lambda x, y: a + (b - a)*x + (d - a)*y + k*x*y
center = f(Fraction(1, 2), Fraction(1, 2))
critical = f(xc, yc)
assert center > 0 > critical
print(json.dumps({"corners_SW_SE_NE_NW": [a, b, c, d], "center": str(center),
                  "critical_xy": [str(xc), str(yc)], "critical": str(critical),
                  "center_positive_connected": True, "bilinear_positive_connected": False}))
