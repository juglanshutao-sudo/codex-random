"""Finite sample directional counterexample from raw bit strings."""
from itertools import product
from fractions import Fraction as F

patterns = list(product((0, 1), repeat=5))
extreme = [x for x in patterns if sum(x) in (0, 5)]
exact, mid = F(len(extreme), len(patterns)), F(len(extreme), 2*len(patterns))
assert (exact, mid) == (F(1,16), F(1,32))
print("discordances=5 patterns=", len(patterns), "extreme=", extreme)
print("b=5: exact=",exact,"mid=",mid)
print("alpha=0.05: null rejection rate exact=0, mid=",exact)
