"""Independent transfer expectations from fixed fits, compared to the live CLI."""
import csv
import io
import math
import statistics as st
import subprocess
import sys

rates = ((.8,.75),(1,1.2),(1.2,.85),(1.35,1.4),(1.55,1.1),(1.7,1.55),(1.95,1.05),(2.1,1.7))
def expected(f,t):
    return math.fsum(math.exp(-h-a)*p*(1+c*t)*math.log1p(c*f)/8
                     for h,a in rates for p,c in zip((1,a,h,h*a),(-h*a,h,a,-1)))
rows = list(csv.DictReader(open('results/prefixes.csv')))
for size in (80,2400):
    fits = [float(r['fitted_rho']) for r in rows if int(r['train'])==size]
    args = [sys.executable,'ledger.py','transfer','--train',str(size),'-.16','-.04','.12']
    cli = csv.DictReader(io.StringIO(subprocess.check_output(args,text=True)))
    for r in cli:
        future = float(r['future_rho'])
        gains = [expected(f,future) for f in fits]
        mean = st.mean(gains)
        delta = 2.0226909200367604*st.stdev(gains)/math.sqrt(len(gains))
        n_positive = sum(g>0 for g in gains)
        assert max(abs(float(r[k])-v) for k,v in zip(('mean_expected_gain','mc_lo95','mc_hi95'),(mean,mean-delta,mean+delta))) < 1e-14
        assert int(r['training_histories_with_positive_expected_gain'])==n_positive
        print(size,future,mean,n_positive)
for r in csv.DictReader(open('boundary.csv')):
    size,eps=int(r['train']),float(r['inset'])
    lo = -1/max(h for h,a in rates)
    hi = 1/max(h*a for h,a in rates)
    fits = [float(x['fitted_rho']) for x in rows if int(x['train'])==size]
    adj = [lo+eps if abs(f-lo)<1e-8 else hi-eps if abs(f-hi)<1e-8 else f for f in fits]
    m = st.mean(expected(f,-.16) for f in adj)
    assert abs(float(r['mean_expected_gain_at_minus_016'])-m)<1e-13
    print('boundary',size,eps,m)
