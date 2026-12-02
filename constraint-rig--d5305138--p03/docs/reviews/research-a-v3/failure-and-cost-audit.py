from pathlib import Path
import sys,json,csv
import numpy as np
root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root));out=Path(__file__).parent
from constraint_rig.model import Rig
from constraint_rig.solver import simulate
cases=[]
for eps in (1e-5,0):
 r=Rig(pivot=(3-eps,0),lengths=(1,1,1),angle=0,steps=20);seen={'force':0,'jacobian':0,'solve':0}
 f,j,s=r.force,r.jac,np.linalg.solve
 def force(t):seen['force']+=1;return f(t)
 def jac(q):seen['jacobian']+=1;return j(q)
 def solve(a,b):seen['solve']+=1;return s(a,b)
 r.force,r.jac,np.linalg.solve=force,jac,solve
 try:rows,info=simulate(r,'triple',audit=True)
 finally:np.linalg.solve=s
 cases.append({'epsilon':eps,'observed_calls':seen,'reported':info,'rows':len(rows)})
 assert seen['force']==info['force'] and seen['jacobian']==info['jacobian']+info['diagnostic_jacobians']
 assert seen['solve']==info['solve']+info['initialization_solves']
legacy=json.loads((root/'evidence/study/results.json').read_text())
h1=list(csv.DictReader((root/'evidence/study/h1.csv').open()));h1checks=[float(x['residual_ratio'])>=1000 and float(x['endpoint_ratio'])<2 for x in h1]
match=list(csv.DictReader((root/'evidence/study/matched.csv').open()));h2={m:float(np.median([float(x['return_norm_m']) for x in match if x['method']==m])) for m in ('rattle','rk4')}
res={'stress_instrumentation':cases,'h1_passes':sum(h1checks),'h1_pairs':len(h1checks),'h2_medians':h2,'replayed_wall_range_seconds':{m:[min(float(x['elapsed_simulation_s']) for x in csv.DictReader((out/'replay/timings.csv').open()) if x['method']==m),max(float(x['elapsed_simulation_s']) for x in csv.DictReader((out/'replay/timings.csv').open()) if x['method']==m)] for m in ('rattle','rk4','triple')}}
(out/'failure-and-cost-results.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
