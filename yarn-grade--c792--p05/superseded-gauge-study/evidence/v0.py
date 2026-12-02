"""Run the independent rounding counterexample before building the converter."""
from fractions import Fraction
from itertools import product

wanted = [Fraction("11.1"), Fraction("14.2")]
allowed = range(5, 24, 3)  # 3n + 2, n >= 1
rounded = [min(allowed, key=lambda x: abs(x - t)) for t in wanted]
pairs = [(a, b) for a, b in product(allowed, repeat=2)
         if 0 < b - a <= 6 and (b - a) % 2 == 0]
joint = min(pairs, key=lambda p: sum(abs(v - t) for v, t in zip(p, wanted)))
assert rounded == [11, 14] and joint == (11, 17)
print(f"Separate endpoint rounding: {rounded}, difference 3, paired shaping impossible")
print(f"Best reachable endpoints: {joint}, difference 6, three paired increases")
