"""Feasibility probe. Diagonal real system x²=2, y²=3; exact bounds."""
from fractions import Fraction as Q

for centers, radius in [([Q("1.41"), Q("1.73")], Q("0.01")),
                        ([Q("1.41"), Q("1.73")], Q("0.001"))]:
    margins, lipschitz = [], []
    for c, square in zip(centers, [2, 3]):
        # Derivative of x - (x²-square)/(2c) lies in [-r/c,r/c].
        bound = radius / abs(c)
        margin = radius - abs((c*c-square)/(2*c)) - bound*radius
        margins.append(str(margin))
        lipschitz.append(bound)
    q = max(lipschitz)
    print("r", radius, "q", q, "coordinate_margins", margins,
          "certified", q < 1 and all(Q(x) > 0 for x in margins))
