"""Compare independent uniform-angle integration with finite-domain calibrations."""
import numpy as np,sys,math
from pathlib import Path
from scipy.stats import f
root=Path(sys.argv[1]).resolve();sys.path.insert(0,str(root))
from calibration import arc_width,calibrated,coverage
theta=(np.arange(100003)+.5)*np.pi/100003-np.pi/2
worst=0;cases=0
for lo,hi in [(-1,1),(-.5,2),(1,np.inf),(-np.inf,.91),(-20,-10),(-np.inf,np.inf),(.315,.315)]:
    low,high=math.atan(lo),math.atan(hi)
    q=np.maximum(abs(np.cos(theta-low)),abs(np.cos(theta-high)))
    q=np.where((low<=theta)&(theta<=high),1.,q)
    width=arc_width(lo,hi)
    for df in (1,10,500):
        for level in (.71,.95,.999):
            c=calibrated(df,level,width)
            exact=np.mean(f.cdf((c/q)**2/2,2,df))
            worst=max(worst,abs(exact-level));cases+=1
            assert abs(exact-level)<1e-7
print('independent 100003 direct directions, endpoint/interior projections and scipy F-CDF',cases,'calibrations, max absolute error',worst)
