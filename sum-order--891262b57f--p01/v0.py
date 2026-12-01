"""Minimal four-block witness, independent of the experimental engine."""
import json
from fractions import Fraction

blocks = [[2.0**54, 1.0, -(2.0**54), 0.0], [1.0]*4, [-1.0]*4, [0.0]*4]
def tree(b):
    return (b[0] + b[1]) + (b[2] + b[3])
def compensate(b):
    total = correction = 0.0
    for value in b:
        new = total + value
        if abs(total) >= abs(value):
            correction += (total-new) + value
        else:
            correction += (value-new) + total
        total = new
    return total + correction
for swapped in (False, True):
    if swapped:
        blocks[0], blocks[3] = blocks[3], blocks[0]
    baseline = [tree(b) for b in blocks]
    outcomes = []
    for i, block in enumerate(blocks):
        replaced = baseline.copy()
        replaced[i] = compensate(block)
        outcomes.append(tree(replaced))
    exact = float(sum((Fraction(x) for b in blocks for x in b), Fraction()))
    print(json.dumps(dict(swapped=swapped, plain=tree(baseline), exact=exact,
                          result_for_each_single_slot=outcomes)))
