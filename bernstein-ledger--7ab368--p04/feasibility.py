"""V0 single-point pilot. Standard-library only."""
from fractions import Fraction as F
from math import comb
import json


def pilot(root):
    a, n = F(root), 7
    t = F(float(a + F(1, 1024)))
    b = [(-a) ** (n - i) * (1 - a) ** i for i in range(n + 1)]
    q = sum(F(float(c)) * comb(n, i) * t**i * (1-t)**(n-i) for i,c in enumerate(b))
    p = (t-a)**n
    return dict(root=root, t_hex=float(t).hex(), degree=n,
                coefficient_relative=float(abs((q-p)/p)), equal=(q==p))


if __name__ == '__main__':
    print(json.dumps([pilot(a) for a in ('3/8','1/3','2/7')], indent=2))
