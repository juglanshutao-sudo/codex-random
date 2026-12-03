"""Integrate over the *full* angular circle without the production formula."""
import json,subprocess,sys,pathlib
import numpy as np
from scipy.stats import f
p=pathlib.Path(sys.argv[1]).resolve()
result=json.loads(subprocess.check_output([sys.executable,'-B',str(p/'run.py'),'--n','19','--interval','-0.3','0.7','--reps','9']))
a,b=np.arctan(result['interval_z'])
angular=np.linspace(0,np.pi,80000,endpoint=False)
start=(angular-a)%np.pi
g=np.where(start<=b-a,1,np.maximum(abs(np.cos(angular-a)),abs(np.cos(angular-b))))
d=next(d for d in result['domains'] if d['domain']=='interval')
c=d['restricted_critical'];coverage=f.cdf(c*c/(2*g*g),2,17).mean()
assert abs(coverage-.95)<1e-9
print('independent 80000-direction quadrature',c,coverage)
