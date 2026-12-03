"""V0 独立几何小试。用数值中点积分考查事先约定的对称带与越界带。"""
from math import exp, log


def numerical_mass(a, b):
    step = (b - a) / 2000
    return sum(exp(-4 * log(2) * (((a + (i + 0.5) * step) - 500) / 20) ** 2)
               for i in range(2000)) * step


left, right = numerical_mass(490, 500), numerical_mass(500, 510)
value = (0.2 * left + 0.6 * right) / (left + right)
print(f'左、右积分 {left:.12f}, {right:.12f}；有效均值 {value:.15f}')
assert abs(value - 0.4) < 1e-12
assert max(600 - 5, 505 - 5) >= min(600 + 5, 505 + 5)
print('600±5 nm 与源带无正长度相交。')
