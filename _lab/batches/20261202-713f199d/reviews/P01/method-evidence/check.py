"""Run from the P01 root. Independent exogenous-response convolution and rounding probe."""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from mpmath import mp

mp.dps = 60
D = mp.mpf
rows = list(csv.DictReader(open('evidence/default/steps.csv')))
errors = []
for row in rows:
    if row['method'] != 'exact_event':
        continue
    storms = [('0', row['ratio'], '1')] if row['case']=='pulse' else [('0.6','1.9','4'),('2.2','2.7','2')]
    def response(t):
        def step(on):
            return -mp.expm1(-(t-on)) if t>on else D(0)
        return sum(D(rate)*(step(D(a))-step(D(b))) for a,b,rate in storms)
    t0, t1 = map(D,(row['start_h'],row['end_h']))
    endpoint = response(t1)
    # Integrate discharge numerically, splitting only at rainfall discontinuities.
    inside = sorted({D(t) for a,b,_ in storms for t in (a,b) if t0<D(t)<t1})
    mean = mp.quad(response,[t0,*inside,t1])/(t1-t0)
    errors.append([abs(endpoint-D(row['q_end'])), abs(mean-D(row['q_mean']))])
print('event rows',len(errors),'max endpoint, mean discrepancy',*[float(max(col)) for col in zip(*errors)])
with tempfile.TemporaryDirectory() as tmp:
    ratio = '2.0000000000000001'
    run = subprocess.run([sys.executable,'-B','reservoir.py','--storage','1','--ratios',ratio,'--out',tmp],capture_output=True,text=True)
    settings = json.loads((Path(tmp)/'settings.json').read_text())
    pulse = next(csv.DictReader(open(Path(tmp)/'summary.csv')))
    x=D(ratio)
    exact_trapezoid_second=(2-x)/(2+x)*(2*x/(2+x))
    print('requested',ratio,'exact two-step trapezoid',float(exact_trapezoid_second),'reported ratio/end/pass',pulse['ratio'],pulse['first_dry_end'],settings['acceptance_passed'])
