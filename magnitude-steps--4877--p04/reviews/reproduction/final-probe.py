"""Direct CLI coverage for n=2, plus an asymptotic width check at n=2e20."""
from decimal import Decimal as D
from pathlib import Path
import sys
import math
import json
import subprocess
import tempfile

with tempfile.TemporaryDirectory() as d:
    f = Path(d)/'in.csv'
    def cli(width):
        cmd = [sys.executable,'magnitude_steps.py',str(f),'--width',str(width),'--first-center','2.0','--json']
        return json.loads(subprocess.check_output(cmd))['results'][0]
    q = 10**(-.2)
    mass = [((s+1)*(1-q)**2*q**s) for s in range(81)]
    exact_in, lr_in = [], []
    for s,p in enumerate(mass):
        f.write_text(f'magnitude,count\n2.0,1\n{D(2)+s*D(".2")},1\n')
        x = cli('.2')
        def included(key):
            low,hi = x[key]
            return low<=1 and (hi=='unbounded' or 1<=hi)
        # Absolute tails at b=1 compared directly to equal-tail 2.5% cutoffs.
        exact = sum(mass[:s+1])>=.025 and 1-sum(mass[:s])>=.025
        assert exact==included('exact95')
        if exact: exact_in.append(s)
        if included('lr95'): lr_in.append(s)
    print('n=2 width=.2 exact accepted',exact_in,'coverage',math.fsum(mass[s] for s in exact_in))
    print('n=2 width=.2 LR accepted',lr_in,'coverage',math.fsum(mass[s] for s in lr_in))
    assert abs(math.fsum(mass[s] for s in exact_in)-.9783887050061604)<1e-12
    for e in (12,16,20,23):
        each = 10**e
        f.write_text(f'magnitude,count\n2,{each}\n2.5,{each}\n')
        x = cli('.5')
        low,high = x['lr95']
        # Negative log-likelihood curvature in x=b*delta*log(10)
        # for n=2*each and sum_steps=each at optimum exp(x)=3.
        info = (2*each)*3/4
        asym_width = 2*math.sqrt(3.841458820694124/info)/(.5*math.log(10))
        ratio=(high-low)/asym_width
        assert low<x['geometric']<high and abs(ratio-1)<1e-3
        print('n',2*each,'endpoints',low,high,'actual width/curvature prediction',ratio)
