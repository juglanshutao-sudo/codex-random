"""Independent exact-arithmetic risk probe, preceding the production model."""
from fractions import Fraction as Q

def concentration(target, markers, added, volume):
    if any(x is None for x in markers) or sum(markers) == 0:
        return None
    return sum(target) * Q(added, volume) / sum(markers)

n = (60, 40)
assert concentration(n, (10, 30), 20000, 2) == 25000
assert concentration(n, (None, None), 20000, 2) is None
assert concentration((10,), (5,), 9000, 1) == 18000
percent = 100 * Q(sum(n), 200)
other_sum = 100 * Q(sum(n), 250)
assert (percent, other_sum) == (50, 40)
print("same preparation, combined counts:", concentration(n, (10, 30), 20000, 2))
print("separate preparation:", concentration((10,), (5,), 9000, 1))
print("absent marker:", concentration(n, (None, None), 20000, 2), "percent:", percent)
print("changed pollen sum:", other_sum, "percent; same concentration: 25000")
# Values transcribed from raw pollen counts F2:G2 and pollen percentages F2:G2.
ratio = Q(118, 28)
from_percent = Q("38.56209150326797") / Q("9.15032679738562")
assert abs(ratio - from_percent) < Q(1, 10**12)
print("FU-1 Picea/Pinus ratio, raw and published:", float(ratio), float(from_percent))
