"""Isolated analytic circle probe predating ellipse solver."""
import math

radius, speed, threshold = 5, 10, 0.4
left, right = -math.sqrt(radius**2)/speed, math.sqrt(radius**2)/speed
def coverage(windows):
    return max(max(0, min(b, right) - max(a, left)) for a, b in windows)

gapped = [(-1, -0.5), (0.5, 1)]
covered = [(-1, -0.5), (0, 0.5), (0.5, 1)]
assert (left, right) == (-0.5, 0.5)
for case, windows, expected in [('gap',gapped,False), ('live',covered,True), ('span',[(-1,1)],True), ('equality',[(0,.4)],True)]:
    duration = coverage(windows)
    print(f'{case}: peak_overlap={duration:.3f}s ruled_out={duration >= threshold}')
    assert (duration >= threshold) == expected
