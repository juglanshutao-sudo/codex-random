import math,sys
from pathlib import Path
import numpy as np
from scipy.integrate import quad
from scipy.stats import norm
from scipy.linalg import expm
here=Path(sys.argv[1]).resolve();sys.path.insert(0,str(here))
from quietbridge import Transform
tr=Transform(128,16,'hann'); x=np.zeros(1024);x[400]=1.25
for dist in (128,127,53):
 pos=400+dist;x[pos]=-.68
 phase=np.arange(65)[:,None]*np.arange(128)[None,:]*(-2j*np.pi/128)
 E=np.exp(phase)/np.sqrt(128)
 def readings(z):
  padded=np.pad(z,64)
  return np.stack([E@(np.hanning(128)*padded[start:start+128]) for start in range(0,1025,16)])
 m1=np.abs(readings(x));real=np.abs(tr.analysis(x));x[pos]*=-1
 gap=np.linalg.norm(m1-abs(readings(x)));err=np.max(abs(real-m1))
 print('impulse separation',dist,'direct DFT delta',gap,'implementation agreement',err);assert err<1e-13 and ((gap<1e-13) if dist==128 else True);x[pos]=0
