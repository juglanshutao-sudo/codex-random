"""Single-plate margin with equally weighted legal bid pairs."""
from itertools import product
from fractions import Fraction

def compare(my_hand, their_hand, value):
    # All ties in this tiny position go to me, as registration mark holder.
    margins = [2 * value if a >= b else -value for a, b in product(my_hand, their_hand)]
    return Fraction(sum(margins), len(margins))

for mine, theirs in [([1, 6], [3, 4]), ([5, 6], [3, 4])]:
    print(f"mine={mine} theirs={theirs} plate=4 bank=4 dry={compare(mine, theirs, 4)}")
