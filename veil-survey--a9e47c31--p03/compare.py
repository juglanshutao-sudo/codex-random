"""Evaluate the registered comparisons from exact risk CSV on stdin."""
from collections import Counter
import csv
from fractions import Fraction as F
from itertools import product
import sys

from veil import ARMS, PREVALENCES, COMPLIANCE_ERRORS


def compare(rows):
    design = tuple(product((2,3,5),(1,4,16,64),PREVALENCES,COMPLIANCE_ERRORS))
    groups = {scenario: {} for scenario in design}
    for data in rows:
        scenario = (int(data['R']),int(data['n']),F(data['p']),F(data['c']))
        if scenario not in groups:
            raise ValueError(f"scenario outside registered grid: {scenario}")
        group = groups[scenario]
        arm = data['arm']
        if arm in group or arm not in ARMS:
            raise ValueError(f"duplicate or unknown arm at {scenario}: {arm}")
        group[arm] = {key: F(value) for key,value in data.items() if key!='arm'}
    checks = Counter()
    witnesses = {}
    for (r,n,p,c), group in groups.items():
        missing = set(ARMS) - group.keys()
        if missing:
            raise ValueError(f"missing {', '.join(sorted(missing))} at {(r,n,p,c)}")
        warner, low, high = (group[arm] for arm in ARMS)
        for row in group.values():
            checks['projection_increases_mse'] += row['clip_mse'] > row['raw_mse']
            if not c and 0 < p < 1:
                checks['nonzero_interior_clip_shift'] += row['clip_shift'] != 0
        if c:
            checks['noncompliance_scenarios'] += 1
            checks['predicted_bias_order'] += high['raw_bias'] < low['raw_bias'] == warner['raw_bias'] < 0
            continue
        for arm in ARMS[1:]:
            row = group[arm]
            checks['paired_compliant'] += 1
            checks['lower_raw_warner'] += warner['raw_mse'] < row['raw_mse']
            delta = row['clip_mse'] - warner['clip_mse']
            ranking = 'warner' if delta > 0 else 'tie' if delta == 0 else 'asymmetric'
            checks['lower_clipped_' + ranking] += 1
            if n >= 4 and 0 < p < 1 and ranking not in witnesses:
                witnesses[ranking] = (r,n,p,arm,warner['clip_mse'],row['clip_mse'])
    return checks, witnesses


if __name__ == '__main__':
    try:
        checks, witnesses = compare(csv.DictReader(sys.stdin, strict=True))
    except (KeyError, ValueError, TypeError, ZeroDivisionError, csv.Error) as exc:
        sys.exit(f"invalid risk CSV: {exc}")
    for key,value in sorted(checks.items()):
        print(key,value)
    for ranking, example in sorted(witnesses.items()):
        print('interior n>=4 example',ranking,*example)
