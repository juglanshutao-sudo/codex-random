"""V0: exhaustive nearest-even search among the finitely many candidates."""
from fractions import Fraction


def nearest(value, precision):
    scale = 2 ** (precision - 1)
    significand = min(range(scale, 2 * scale + 1),
                      key=lambda n: (abs(value - Fraction(n, scale)), n % 2))
    return Fraction(significand, scale)


source = Fraction(73, 64)
middle = nearest(source, 4)
via = nearest(middle, 3)
direct = nearest(source, 3)
print(f"x={source} q=4 p=3 middle={middle} via={via} direct={direct}")
assert (middle, via, direct) == (Fraction(9, 8), 1, Fraction(5, 4))
print("PASS")
