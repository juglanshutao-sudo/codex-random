"""Independent hand-calculation oracle for the public grade and boundary cases."""
from fractions import Fraction as F
from math import ceil, floor

first = sum([1] * 5 + [2] * 3 + [3] + [4] * 2)
area = 120 * F(45, 36)
rate = first * 100 / area
print(f"V-Trust count reconstruction: {first} points / {area} yd² * 100 = {rate} = {float(rate):.8f}")

# Metric tape labels converted to yards. An interval ending at 3 yd never enters yard 4.
start = F("0.9144") / F("0.9144")
stop = F("2.7432") / F("0.9144")
touched = list(range(floor(start), ceil(stop)))
raw = [4 + 2, 4]
charges = [min(4, n) for n in raw]
area2 = F(10) * F(36,36) + F(10) * F(54,36)
lot = 100 * (first + sum(charges)) / (area + area2)
print(f"Interval [1,3) yd: buckets {touched}, nominal {raw}, charged {charges}")
print(f"Second area {area2} yd²; combined grade {lot}; simple mean {(rate + 8*100/area2)/2}")
assert (rate, touched, lot) == (F(44,3), [1,2], F(120,7))
