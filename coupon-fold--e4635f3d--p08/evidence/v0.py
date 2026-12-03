"""Independent tangent construction for the first calibration coupon."""
import math
r, t, k, a = 2.0, 1.0, 0.4, math.pi / 2
cut = (50 - (r+t)*math.tan(a/2))*2 + (r+k*t)*a
bd = 100 - cut
inferred = ((2*(r+t)*math.tan(a/2) - bd)/a - r)/t
print(f"tangent blank = {cut:.8f} mm; BD = {bd:.8f} mm; K = {inferred:.8f}")
assert abs(cut - 97.76991118) < 1e-8 and abs(inferred-k) < 1e-12
