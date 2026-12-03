"""Audit two-dimensional sign areas by exact integration over vertical slices."""
from fractions import Fraction as F
from pathlib import Path
from sys import argv
import json
data = json.loads((Path(argv[1]) / 'evidence/envelopes.json').read_text())
for row in data:
    baseline = row['input']
    a,b,t = [F(baseline[k]) for k in ('light','heavy','odds_ratio')]
    c,d = [t*p/(1-p+t*p) for p in (a,b)]
    u,U = map(F,row['old_range'])
    v,V = map(F,row['new_range'])
    def diff(x,y):
        return c + (d-c)*y - a - (b-a)*x
    values = [diff(x,y) for x in (u,U) for y in (v,V)]
    assert min(values) == F(row['minimum']['crude_difference'])
    assert max(values) == F(row['maximum']['crude_difference'])
    if min(values)==max(values):
        lower = int(min(values)<0)
        tie = int(min(values)==0)
    elif u==U or v==V:
        lower = max(F(0),min(F(1), -min(values)/(max(values)-min(values))))
        tie = 0
    else:
        # Nonsingular rectangles above with nonconstant strata have two nonzero slopes.
        cuts = sorted({u,U} | {x for y in (v,V) if u < (x := (c+(d-c)*y-a)/(b-a)) < U})
        def fraction_y(x):
            root = (a+(b-a)*x-c)/(d-c)
            left = min(F(1),max(F(0),(root-v)/(V-v)))
            return left if d>c else 1-left
        lower = sum((right-left)*(fraction_y(left)+fraction_y(right))/2
                    for left,right in zip(cuts,cuts[1:])) / (U-u)
        tie = 0
    assert [lower,tie,1-lower-tie] == [F(row['direction_share'][k]) for k in ('lower','tie','higher')]
    print(row['scenario'],row['window'],'min',min(values),'max',max(values),'lower',lower,'tie',tie)
