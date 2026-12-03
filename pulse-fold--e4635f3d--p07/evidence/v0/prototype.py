import json, numpy as np
import sys
from pathlib import Path
a=np.memmap(sys.argv[1],dtype='<u2',mode='r',offset=388).reshape(-1,256)
freq=441.4-np.arange(256)*0.13671875
P=.714468290759
dt=.0004681142857142857
dd=4148.808*(1/freq**2-1/max(freq)**2)/dt
dm=26.8644275665
cal=a[::53].astype(float)
mean=cal.mean(0); std=cal.std(0); good=(std>0)&(std<8*np.median(std))
trial=[]
for D in [0,dm,2*dm]:
 s=np.zeros(128); w=np.zeros(128)
 for c in np.flatnonzero(good):
  n=a.shape[0]-round(2*dm*dd[c]); k=round(D*dd[c])
  q=np.floor((np.arange(n)*dt/P % 1)*128).astype(int)
  s+=np.bincount(q,weights=(a[k:k+n,c]-mean[c])/std[c],minlength=128)
  w+=np.bincount(q,minlength=128)
 y=s/w
 trial.append(dict(dm=D,peak_bin=int(y.argmax()),peak=float(y.max()),valid=int(w.sum())))
print(json.dumps(dict(shape=list(a.shape),good=int(good.sum()),maximum_delay_seconds=float(dd.max()*dm*dt),results=trial),indent=2))
