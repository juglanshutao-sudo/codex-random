"""仅计算估计器的独立简表，使用分数保留中间精度。"""
from fractions import Fraction as F

s = None
for r in (600, 300, 900):
    if s is None:
        s, v = F(r), F(r, 2)
    else:
        v, s = (3 * v + abs(s - r)) / 4, (7 * s + r) / 8
    print(r, s, v, max(1000, s + max(1, 4 * v)))
