import math,sys
from pathlib import Path
import numpy as np
from scipy.integrate import quad
from scipy.stats import norm
from scipy.linalg import expm
here=Path(sys.argv[1]).resolve();sys.path.insert(0,str(here))
import shrinkage as s
rng=np.random.default_rng(413);x=rng.normal(size=(19,5));A=rng.normal(size=(5,5));pop=A@A.T+.3*np.eye(5);sm=s.fit_sample(x)
for a in [0,.22,1.]:
 V=(1-a)*(x.T@x)/len(x)+a*np.eye(5)*np.trace(x.T@x)/(len(x)*5)
 fro=((V-pop)**2).sum()/(pop**2).sum()
 risk=(np.trace(np.linalg.solve(V,pop))-5+np.linalg.slogdet(V)[1]-np.linalg.slogdet(pop)[1])/10
 got=s.risk(sm,[a],pop);err=max(abs(got[0][0]-fro),abs(got[1][0]-risk))
 print('alpha',a,'independent matrix calculation',fro,risk,'error',err);assert err<1e-10
