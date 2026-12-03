"""Explicit four-tail witness, before implementing the generic solver."""
from fractions import Fraction as F
import json

width, root_depth, tail_stock = 120, 18, 12
offset = F(root_depth, 6)
left, right, n, ratio = 7, 9, 4, 2
pin = F(width-left-right-2*n*offset, ratio*n+n-1)
root_tail = ratio*pin
tip_tail = root_tail+2*offset
pitch = tip_tail+pin
tip = [F(left)+j*pitch+k for j in range(n) for k in (0, tip_tail)]
root = [v+(offset if j%2 == 0 else -offset) for j,v in enumerate(tip)]
assert left + right + n*tip_tail + (n-1)*pin == width
assert root[-1] == width-right-offset
assert F(left) + n*pitch - (width-right) == pin
assert all(tip[i+1]-tip[i] > 0 for i in range(2*n-1))
assert [F(width)-v for v in reversed(tip)] != tip
print(json.dumps(dict(width=width, pin_stock=root_depth, tail_stock=tail_stock,
   pitch=str(pitch), internal_pin_tip=str(pin), root_tail=str(root_tail),
   knife_run=str(offset), tail_tip=[str(x) for x in tip],
   pin_outside_from_B=[str(width-x) for x in reversed(tip)],
   tip_closure=0, overshoot=str(pin), unresolved="no print-space or fold orientation test yet"),indent=2))
