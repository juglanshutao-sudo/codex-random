"""手算、可证伪的小实验：20 °C 近似空气中的 4:1 扩张。"""
from cmath import exp
from math import pi
c, rho, f = 343, 1.2, 1000
z1, z2, z3 = [rho*c/s for s in (.0001, .0002, .0004)]
length = c/(4*f)
r12, r23 = (z2-z1)/(z2+z1), (z3-z2)/(z3+z2)
delay = exp(-4j*pi*f*length/c)
r = (r12+r23*delay)/(1+r12*r23*delay)
bare = ((z3-z1)/(z3+z1))**2
print(f'L={1000*length:.3f} mm; direct={bare:.6f}; matched={abs(r)**2:.4g}')
assert abs(bare-.36)<1e-14 and abs(r)**2<1e-10
