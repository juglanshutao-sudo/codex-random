import math,sys
from pathlib import Path
import numpy as np
from scipy.integrate import quad
from scipy.stats import norm
from scipy.linalg import expm
here=Path(sys.argv[1]).resolve();sys.path.insert(0,str(here))
from transport import solve
c=np.array([[0.,1.],[1.,0.]]);a=np.array([.5,.5])
for t in (.6,.13,.031):
 # locate declared argument convention in source
 import inspect
 params=list(inspect.signature(solve).parameters)
 kw=dict(c=c,a=a,b=a,e=t,method='log',budget=33)
 out=solve(**kw); exp=1/(1+math.exp(1/t));print('temperature',t,'exact',exp,'observed',out['raw_linear'],'marginal L1',out['marginal_l1']);assert abs(out['raw_linear']-exp)<1e-12
