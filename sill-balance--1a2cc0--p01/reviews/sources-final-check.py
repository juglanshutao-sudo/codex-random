"""Off-matrix wet-step cell averages from dense independent characteristic samples."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from scatter import compare_waves, exact_discharge

height, amp, t, n = 0.64, 2e-5, 0.613, 64
c1, c2 = np.sqrt(9.81), np.sqrt(9.81*(1-height))
r = (c1-c2)/(c1+c2)
def pulse(x):
    d = (x-3.5)/0.85
    return np.where(abs(d)<1, np.cos(np.pi*d/2)**2, 0)
x = (np.arange(n*2048)+0.5)*10/(n*2048)
q = np.where(x<5, c1*(pulse(x-c1*t)-pulse(x+c1*t)-r*pulse(10-x-c1*t)),
             c2*(1+r)*pulse(5+(x-5)*c1/c2-c1*t))*amp/2
truth = q.reshape(n,-1).mean(axis=1)
error = max(abs(exact_discharge(height,amp,t,n)-truth))
print("off-grid analytic cell mean / independent quadrature max abs",error)
for cells in (256, 512, 1024):
    rows,_=compare_waves(height,amp,t,cells,n)
    print(cells,[(row["method"],row["relative_profile_error"]) for row in rows if row["region"]=="downstream"])
