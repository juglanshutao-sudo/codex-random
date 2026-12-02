"""Four equiprobable cycle positions from equally frequent 1/3-tick gaps."""
from fractions import Fraction as F

states = [(length, age) for length in (1, 3) for age in range(length)]
assert sum(F(length, 4) for length, age in states) == F(5, 2)
assert sum(F(length - age, 4) for length, age in states) == F(7, 4)
assert sum(F(min(length - age, 1), 4) for length, age in states) == 1
print("4 equiprobable positions: ordinary gap 2, inspected gap 5/2, wait 7/4, W=1 recorded wait 1")
