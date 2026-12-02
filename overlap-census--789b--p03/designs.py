from fractions import Fraction as F
from census import Design

balanced = (F(1, 2), F(1, 2))
favor_a = (F(9, 10), F(1, 2))
favor_b = (F(1, 10), F(1, 2))
only_a = (F(1, 2), F(0))
only_b = (F(0), F(1, 2))

DESIGNS = {
    "sparse": Design(24, 12, 3, 3, balanced, balanced),
    "uniform": Design(24, 12, 8, 8, balanced, balanced),
    "dense": Design(24, 12, 12, 12, balanced, balanced),
    "one-visit": Design(24, 12, 8, 8, favor_a, balanced),
    "aligned": Design(24, 12, 8, 8, favor_a, favor_a),
    "opposed": Design(24, 12, 8, 8, favor_a, favor_b),
    "visible12": Design(12, 12, 8, 8, only_a, only_a),
    "hidden12": Design(24, 12, 8, 8, only_a, only_a),
    "disjoint": Design(24, 12, 8, 8, only_a, only_b),
}
