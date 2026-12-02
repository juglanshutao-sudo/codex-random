import csv, math,pathlib
import numpy as np
root=pathlib.Path.cwd(); u=np.linspace(-1,1,256); edges=(u[1:]+u[:-1])/2; mu=lambda v:np.sign(v)*np.expm1(abs(v)*np.log(256))/255
rows=list(csv.DictReader((root/'evidence/levels.csv').open())); largest=0
for row in rows:
 a=10**(int(row['peak_dbfs'])/20)
 # All 8 x 2000 phases form the same set of angles as one 16000-angle sweep.
 x=a*np.sin(2*np.pi*np.arange(16000)/16000)
 for key,levels,bounds in [('linear',u,edges),('mulaw',mu(u),mu(edges))]:
  # Float ties are selected differently at exact midpoints, but squared tie error matches for linear; zero has symmetric decoded values.
  y=levels[np.searchsorted(bounds,x,side='right')]; sqnr=10*np.log10(np.dot(x,x)/np.dot(x-y,x-y));largest=max(largest,abs(sqnr-float(row[key+'_sqnr'])))
print('rows',len(rows),'max independent SQNR difference (dB)',largest);assert largest<1e-9
