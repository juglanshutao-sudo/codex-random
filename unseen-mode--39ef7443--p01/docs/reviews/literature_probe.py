import math,sys
from pathlib import Path
import numpy as np
from scipy.integrate import quad
from scipy.stats import norm
from scipy.linalg import expm
here=Path(sys.argv[1]).resolve();sys.path.insert(0,str(here))
from study import Cell,truths,diagnostics
c=Cell(128,'review',7,.21,.002,512);threshold=c.d/2
density=lambda x:(1-c.p)*norm.pdf(x)+c.p*norm.pdf(x-c.d)
oracle=np.array([quad(density,threshold,np.inf)[0],quad(lambda x:density(x)*(.5+.5*np.cos(2*np.pi*x/c.d)),-14,21)[0]])
err=np.max(abs(oracle-truths(c)));print('quadrature',oracle.tolist(),'absolute error',err);assert err<1e-11
print('constant-weight result',str(diagnostics(np.ones(512)*2.7))[-120:]);print('latent no visit',math.exp(512*math.log1p(-.002)))
