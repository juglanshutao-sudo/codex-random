"""Independent midpoint simulation. Uses plain floats and a linear search of bus visits."""
import csv
import math
from fractions import Fraction
from pathlib import Path
import sys


def catch(time, table, period):
    phase = time % period
    return min(stop-phase for stop in [*table,period] if stop >= phase)


def simulate(row, n=4000):
    original, shaped = [[float(Fraction(x)) for x in row[key].split()] for key in ('original','shaped')]
    period, lead = map(float, [Fraction(row['period']),Fraction(row['lead'])])
    model = row['model']
    if model == 'pulse':
        phase = float(Fraction(row['pulse_phase']))
        riders = [(phase,phase)]
    elif model == 'uniform':
        riders = ((period*(i+.5)/n,period*(i+.5)/n) for i in range(n))
    else:
        targets = original if model=='old-info' else shaped
        riders = ((a-(i+.5)*lead/n,b-(i+.5)*lead/n)
                  for a,b in zip(original,targets) for i in range(n))
    u,v = [],[]
    worse = 0
    for a,b in riders:
        before,after = catch(a,original,period),catch(b,shaped,period)
        u.append(before)
        v.append(after)
        worse += after-before>1e-10
    u.sort()
    v.sort()
    j = math.ceil(.95*len(u))-1
    return [sum(u)/len(u),sum(v)/len(v),u[j],v[j],worse/len(u)]


if __name__ == '__main__':
    keys = ['before_mean','after_mean','before_p95','after_p95','share_worse']
    errors = [0.0]*len(keys)
    with Path(__file__).with_name('evidence').joinpath('sweep.csv').open() as fp:
        for count,row in enumerate(csv.DictReader(fp),1):
            approx = simulate(row)
            errors = [max(old, abs(est-float(Fraction(row[k])))) for old,est,k in zip(errors,approx,keys)]
    print(f'{count} configurations; 4000 midpoint phases per continuous cohort')
    for key,err in zip(keys,errors):
        print(f'max absolute {key} deviation = {err:.8f}')
    sys.exit(0 if count == 144 and all(e<tol for e,tol in zip(errors,[.01,.01,.02,.02,.002])) else 1)
