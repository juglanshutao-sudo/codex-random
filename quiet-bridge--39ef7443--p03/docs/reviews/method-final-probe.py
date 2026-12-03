"""Independent final method checks. Run from the project directory."""
import csv
import math
import sys
from pathlib import Path
from collections import defaultdict
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from quietbridge import FAMILIES,Transform,packets
tr=Transform(128,32,'gaussian')
template_errors=defaultdict(list)
seen=0
for level in (.001,.01,.1):
    for family in FAMILIES:
        for seed in range(8):
            p=packets(family,192,level,seed)
            f=packets(family,192,level,seed,flip="packet")
            np.testing.assert_array_equal(p.plus,f.plus)
            np.testing.assert_array_equal(f.plus[:608],f.minus[:608])
            np.testing.assert_array_equal(f.plus[608:],-f.minus[608:])
            def delta(a,b):
                return abs(tr.analysis(a))-abs(tr.analysis(b))
            def bridge(x):
                return np.r_[np.zeros(416),x[416:608],np.zeros(416)]
            half=delta(p.plus,p.minus)
            fixed=delta(f.plus,f.minus)
            np.testing.assert_array_equal(half,delta(bridge(p.plus),bridge(p.minus)))
            for mode,z,centers in (('half',half,[480,512,544]),('fixed',fixed,[576,608,640])):
                assert list(np.flatnonzero(np.any(z!=0,axis=1))*32)==centers
                template_errors[level,mode].append(.5*math.erfc(np.linalg.norm(z)/(.06*math.sqrt(2))))
            seen+=1
print("explicit bridge ablations",seen,"error probabilities at .01",np.mean(template_errors[.01,'half']),np.mean(template_errors[.01,'fixed']))
# Closed-form magnitudes of the DFT of two weighted impulses.
checked=0
worst=0
ties=0
with open('geometry-results/alignments.csv') as io:
    for r in csv.DictReader(io):
        n,h=int(r['size']),int(r['hop'])
        a,b=int(r['left']),int(r['right'])
        w=np.hanning(n) if r['window']=='hann' else np.exp(-.5*((np.arange(n)-(n-1)/2)/(n/6))**2)
        total=0.
        centers=[]
        for center in range(0,1025,h):
            i,j=a-center+n//2,b-center+n//2
            if not(0<=i<n and 0<=j<n) or not w[i]*w[j]:
                continue
            centers.append(center)
            A,B=1.25*w[i],.68*w[j]
            phase=np.exp(-2j*np.pi*(b-a)*np.arange(n//2+1)/n)
            gap=(abs(A+B*phase)-abs(A-B*phase))/math.sqrt(n)
            total+=gap@gap
        assert ' '.join(map(str,centers))==r['shared_centers']
        assert (not centers)==bool(int(r['exact_equal']))
        expected=.5*math.erfc(math.sqrt(total)/(.06*math.sqrt(2)))
        assert abs(float(r['predicted_error'])-expected)<1e-12
        worst=max(worst,abs(float(r['distance'])-math.sqrt(total)))
        ties+=int(r['exact_equal'])
        checked+=1
assert checked==4320 and worst<1e-12
print("analytical DFT geometry checks",checked,"exact ties",ties,"max norm discrepancy",worst)
