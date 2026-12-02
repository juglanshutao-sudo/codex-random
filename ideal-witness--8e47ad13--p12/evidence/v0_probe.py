"""Fixed regression: quotients obtained from a completed basis need lifting."""
from sympy import QQ, ring

R, x, y = ring("x,y", QQ, order="lex")
f, g = 2*x*y - 2, 3*x - 3*y**2
target = y**3 - 1
raw_remainder = target.div([f, g])[1]
derived = f * QQ(1, 2) - y * g * QQ(1, 3)
positive = target.div([x-y**2, derived])[1]
negative = (y**3+1).div([x-y**2, derived])[1]
assert raw_remainder == target and derived == target and not positive and negative == 2
print(f"raw remainder = {raw_remainder}\nf/2-y*g/3 = {derived}\npositive NF = {positive}\nneighbor NF = {negative}")
