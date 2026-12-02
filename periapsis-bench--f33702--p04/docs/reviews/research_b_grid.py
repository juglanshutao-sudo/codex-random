"""Independent Decimal root and half-angle estimate for the 40 confirmatory inputs."""
import csv
import math
import sys
from collections import defaultdict
from decimal import Decimal as D
from fractions import Fraction as F
from pathlib import Path
from statistics import median

from research_b_oracle import residual, to_decimal, trig_remainder

calls = defaultdict(list)
witnesses = []
with Path(sys.argv[1]).open() as file:
    for row in csv.DictReader(file):
        if row['group'] != 'grid':
            continue
        calls[row['method']].append(int(row['evaluations']))
        if row['method'] != 'loose':
            continue
        e, m, trial = (F.from_float(float.fromhex(row['e_hex'])),
                       F.from_float(float.fromhex(row['M_hex'])), F.from_float(float(row['E'])))
        delta = to_decimal(1-e)
        root = min(D(4), to_decimal(m)/delta)
        for _ in range(130):
            # From above the positive root, convexity keeps Newton descending.
            derivative = delta + to_decimal(e)*trig_remainder(root, 2)
            correction = residual(e,m,F(root))/derivative
            root -= correction
            if abs(correction) < D('1e-100'):
                break
        else:
            raise AssertionError("reference root did not converge")
        true_nu = 2*math.atan(math.sqrt(float((1+e)/(1-e)))*math.tan(float(root)/2))
        error = abs(math.remainder(true_nu - float(row['true_anomaly']), 2*math.pi))
        assert abs(error - float(row['angle_error'])) < 1e-15
        if error > 1e-6 and abs(residual(e,m,trial)) <= D('1e-14'):
            witnesses.append(error)
assert len(witnesses) == 22
print('grid residual-evaluation medians', {k: median(v) for k,v in calls.items()})
print('independent witnesses', len(witnesses), 'worst radians',max(witnesses))
