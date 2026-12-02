"""Run from frozen project, reading default output supplied as argv[1]."""
import csv,json,sys
from pathlib import Path
import numpy as np
from scipy.optimize import differential_evolution
sys.path.insert(0,str(Path.cwd()))
from thermal import Profile
run=Path(sys.argv[1])
design=json.loads((run/'design.json').read_text())
for method,times in design['seconds'].items():
 t=np.array(times); worst=0.
 for f,s,w in design['envelope']:
  p=np.array([np.log(f),np.log(s),w])
  def sig(x):return x[2]*np.exp(-t/np.exp(x[0]))+(1-x[2])*np.exp(-t/np.exp(x[1]))
  h=1e-5
  d=np.column_stack([(sig(p+h*v)-sig(p-h*v))/(2*h) for v in np.eye(3)])
  worst=max(worst,*np.diag(np.linalg.pinv(d)@np.linalg.pinv(d).T)[:2])
 actual=design['worst_local_variance_per_unit_noise'][method]
 print(method,'numerical Fisher',worst,'reported',actual)
 assert np.isclose(worst,actual,rtol=1e-8)
rng=np.random.default_rng(50917)
t=np.geomspace(.05,20,12)
for f,s,w,sd in [(1,3.2,.4,.009),(1,1.01,.52,.009),(1,1,.01,.003),(.4,13,.05,.015)]:
 y=w*np.exp(-t/f)+(1-w)*np.exp(-t/s)+rng.normal(0,sd,len(t))
 def rss(x):
  f1,s1=sorted(np.exp(x)); a,b=np.exp(-t/f1),np.exp(-t/s1)
  dt=a-b
  w=np.clip(np.dot(y-b,dt)/(np.dot(dt,dt) or 1),0,1)
  return np.sum((y-b-w*dt)**2)
 sol=differential_evolution(rss,[np.log([.25,24])]*2,seed=407,tol=1e-11,popsize=24)
 rep=Profile(t).estimate(y,sd)
 print(f,s,w,'likelihood RSS',rep['rss'],sol.fun,'delta chisquare',(rep['rss']-sol.fun)/sd**2)
 assert abs(rep['rss']-sol.fun)<.01*sd**2
