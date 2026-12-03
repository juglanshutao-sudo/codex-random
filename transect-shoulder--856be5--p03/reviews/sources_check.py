"""Independent conditional errors, Poisson likelihood and calibration reanalysis."""
import csv
import io
import math
import statistics as s
import subprocess
import sys
from pathlib import Path

def rows(path):
    with open(path) as f:
        return list(csv.DictReader(f))
data=rows('demo/study/replicates.csv')
assert len(data)==3200
for length in [1,80]:
    a=[r for r in data if float(r['length_km'])==length and float(r['sigma_true_m'])==50 and float(r['g0'])==1]
    d=[abs(float(r['strip_per_km2'])-30)-abs(float(r['corrected_per_km2'])-30) for r in a if int(r['n'])>=3]
    mean=s.mean(d)
    half=1.96*s.stdev(d)/len(d)**.5
    print('length, total, eligible, gain, CI',length,len(a),len(d),mean,(mean-half,mean+half))
    assert mean+half<0 if length==1 else mean-half>0
dist=[float(r['distance_m']) for r in rows('demo/survey/detections.csv')]
sigma=50
mu=sigma*math.sqrt(math.pi/2)*math.erf(100/(math.sqrt(2)*sigma))
for row in rows('demo/study/ridge.csv'):
    intensity=2*80*float(row['g0'])*float(row['density_per_km2'])/1000
    ll=-intensity*mu + sum(math.log(intensity)-y*y/(2*sigma*sigma) for y in dist)
    assert abs(ll-float(row['loglik']))<3e-12
print('ridge 5 models, n',len(dist),'loglik',ll)
if Path('calibrate.py').exists():
    output=subprocess.check_output([sys.executable,'calibrate.py'],text=True)
    records=list(csv.DictReader(io.StringIO(output)))
    assert records==rows('evidence/v3/calibration.csv')
    by={}
    for common in [1,.8]:
        a=[r for r in records if float(r['shared_availability'])==common]
        by[common]=[float(r['single']) for r in a]
        values=[float(r['single'])*int(r['n_b'])/int(r['n_both']) for r in a]
        assert all(math.isclose(v,float(r['calibrated']),rel_tol=1e-14) for v,r in zip(values,a))
        print('shared, repeats / mean single, calibrated',common,len(a),s.mean(by[common]),s.mean(values))
    assert by[1]==by[.8]
