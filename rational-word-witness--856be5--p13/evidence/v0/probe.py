"""Executable risk probe, independent of the comparison program."""
from fractions import Fraction
from math import comb

for length in range(5):
    row = [Fraction(comb(4, i) * i**length) for i in range(5)]
    left, right = sum(row[::2]), sum(row[1::2])
    print(f"length={length} raw={[str(v) for v in row]} left={left} right={right} difference={left-right}")
    assert left - right == (24 if length == 4 else 0)
large = 2**54
print(f"unit gap: exact={Fraction(large+1)-large}, binary64={float(large+1)-float(large)}")
assert Fraction(large + 1) - large == 1 and float(large + 1) == float(large)
