"""Small runnable probes recorded before the reusable solver was built."""
from fractions import Fraction as F

a = [F(2,5), F(0), F(3,5)]
critical = 0.0
for _ in range(100):
    critical = (1 + critical * critical) / 2
print("critical q_100 =", format(critical, ".12f"))
print("critical missed =", format(1 - critical, ".12f"))
print("A roots (quadratic factored) =", a[0] / a[2], "and 1")
print("B minimum root = 0; identity: G(0)=0, G(1/2)=1/2, G(1)=1")
zero_at_two = a[0] + a[2] * a[0]**2
print("A q_2 via conditioning on first generation =", zero_at_two)
print("A eventual for two founders =", (a[0] / a[2])**2)
assert 1-critical > .01 and zero_at_two == F(62,125)
