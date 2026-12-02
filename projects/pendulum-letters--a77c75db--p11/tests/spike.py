"""Bound chord approximation and demonstrate a pen-up gap on the default score."""
from math import sin, exp, tau, hypot
from json import dumps

def point(t):
    return (320 * exp(-0.009*t)*sin(tau*.68*t+.2),
            220 * exp(-0.013*t)*sin(tau*1.022*t+.85))

def worst(rate):
    errors = []
    for i in range(72*rate):
        a, b, mid = point(i/rate), point((i+1)/rate), point((i+.5)/rate)
        errors.append(hypot((a[0]+b[0])/2-mid[0], (a[1]+b[1])/2-mid[1]))
    return max(errors)

gate = [1,1,0,1,0,0,1,1,1,0,1,1]
intervals = []
for i, value in enumerate(gate):
    if not value:
        continue
    if i and gate[i-1]:
        intervals[-1][1] = (i+1)*6
    else:
        intervals.append([i*6,(i+1)*6])
result = {"canvas_units": [1000,700], "gate": gate, "down_intervals_s": intervals,
          "max_midpoint_error_units": {str(hz): round(worst(hz),5) for hz in (24,60,120)},
          "predeclared_limit": "0.15 canvas units at 120 samples/s, four independent strokes"}
print(dumps(result, indent=2))
assert worst(120) < .15 and len(intervals) == 4
