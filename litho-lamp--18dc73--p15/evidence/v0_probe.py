"""Three-step hand calculation, followed by a genuinely ambiguous curve."""
from bisect import bisect_left
from math import isclose

def inverse(knots, target):
    brightness, thickness = zip(*sorted(knots))
    i = bisect_left(brightness, target)
    if i == 0:
        return thickness[0]
    if i == len(knots):
        return thickness[-1]
    f = (target - brightness[i-1]) / (brightness[i] - brightness[i-1])
    return thickness[i-1] * (1-f) + thickness[i] * f

samples = [(0.9, 1), (0.5, 2), (0.1, 3)]
for t, expected in [(0, 3), (0.3, 2.5), (0.5, 2), (0.7, 1.5), (1, 1)]:
    actual = inverse(samples, t)
    assert isclose(actual, expected)
    print(f"linear target {t:.1f} -> {actual:.2f} mm; hand expected {expected:.2f}")
print("Plateau at 0.5 across 1.6–2.0 mm has multiple solutions. Select 1.6 mm at an exact match; interpolate from 2.0 mm toward darker measurements.")
