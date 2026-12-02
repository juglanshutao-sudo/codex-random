"""V0: exact cardinal-loop oracle plus an independent real-world control check."""
from fractions import Fraction
from math import cos, hypot, radians, sin

east = [100, 0, -99, 0]
north = [0, 60, 0, -60]
lengths = [100, 60, 99, 60]
perimeter = sum(lengths)
raw_gap = sum(east)
corrections = [-Fraction(raw_gap * d, perimeter) for d in lengths]
assert raw_gap == 1 and sum(north) == 0
assert sum(east) + sum(corrections) == 0
assert perimeter / raw_gap < 1000
print("loop: raw = (+1, 0); perimeter = 319; precision = 1:319; threshold 1:1000 FAIL")
print("east corrections:", ", ".join(str(c) for c in corrections), "; adjusted gap = 0")

# Known-point traverse, Willis St, 2007. Sexagesimal bearings from UNSW Ch 4 Ex 3.
dms = [(279, 23, 6), (212, 49, 34), (179, 44, 0)]
azimuth = [radians(d + m / 60 + s / 3600) for d, m, s in dms]
distances = [62.7694, 44.2769, 87.6276]
de = sum(d * sin(a) for d, a in zip(distances, azimuth)) - (336547.541 - 336633.044)
dn = sum(d * cos(a) for d, a in zip(distances, azimuth)) - (6245280.759 - 6245395.354)
assert abs(de + 0.0205) < 0.001 and abs(dn + 0.0027) < 0.001
print(f"Willis St: observed minus control ({de:+.6f}, {dn:+.6f}) m; ratio 1:{sum(distances)/hypot(de,dn):.1f}")
