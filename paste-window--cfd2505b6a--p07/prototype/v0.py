"""隔离实验：圆角轮廓分解为核矩形和圆盘，再取核间距。"""
import json
from math import hypot, pi, sqrt


def clearance(a, b):
    x1, y1, w1, h1, r1 = a
    x2, y2, w2, h2, r2 = b
    dx = max(0, abs(x1 - x2) - (w1 + w2)/2 + r1 + r2)
    dy = max(0, abs(y1 - y2) - (h1 + h2)/2 + r1 + r2)
    return max(0, hypot(dx, dy) - r1 - r2)


def measure(name, actual, expected):
    assert abs(actual-expected) < 1e-12
    return dict(name=name, actual=actual, expected=expected)


d, t = 0.4, 0.1
checks = [
    measure("circle A/Pt", pi*(d/2)**2/(pi*d*t), 1.0),
    measure("double thickness", pi*(d/2)**2/(pi*d*2*t), 0.5),
    measure("diagonal circles", clearance((0,0,1,1,.5),(.8,.8,1,1,.5)), hypot(.8,.8)-1),
    measure("capsule to rectangle corner", clearance((0,0,1,.4,.2),(1,.5,.4,.4,0)), hypot(.5,.3)-.2),
    measure("tangent parallel capsules", clearance((0,0,.3,1,.15),(.3,0,.3,1,.15)), 0),
]
print(json.dumps({"checks":checks,"unknowns":["Gerber modal syntax and state rejection", "physical grouping of overlaps", "manufacturing transfer efficiency"]},indent=2))
