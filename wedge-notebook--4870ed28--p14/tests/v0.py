"""First two-coordinate calculation, independent of the notebook engine."""
from fractions import Fraction as Q

a, b = (Q(1, 2), 1, 0), (1, 2, 1)
area = {(i, j): a[i] * b[j] - a[j] * b[i]
        for i, j in ((0, 1), (0, 2), (1, 2))}
patch = [(1, 1), (2, -1), (0, Q(1, 2))]
value = sum(v * (patch[i][0]*patch[j][1] - patch[i][1]*patch[j][0])
            for (i, j), v in area.items())
assert list(area.values()) == [0, Q(1, 2), 1] and value == Q(5, 4)
print("xy=0, xz=1/2, yz=1; patch area=5/4; rank-one pullback area=0")
