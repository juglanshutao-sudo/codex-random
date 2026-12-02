from pathlib import Path
import sys,json,csv,math
import numpy as np
from numpy.polynomial.legendre import leggauss
root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root))
from bridge_ratio.moments import check
from bridge_ratio.model import Case
rows=list(csv.DictReader((root/'evidence/study/map.csv').open()))
witness=[int(r['cell']) for r in rows if r['domain']=='bounded' and float(r['margin_V'])<=4*float(r['halfwidth_V']) and (float(r['gum_hi'])<.93 or float(r['gum_lo'])>.97) and float(r['mc_lo'])>=.94 and float(r['mc_hi'])<=.96]
c=Case.parse({'rref':1000,'vin':1,'vout':.8,'errors':{'vin':{'halfwidth':.1}}})
q=check(c,32);mu=4000*math.log(3);sd=math.sqrt(800**2/(.1*.3)-mu*mu)
cells=json.loads((root/'evidence/study/cells.json').read_text());h2=[]
# Independent four-dimensional tensor integration; no analytic marginalization from moments.py.
x,w=leggauss(18);z=np.array(np.meshgrid(x,x,x,x,indexing='ij')).reshape(4,-1);weights=np.prod(np.array(np.meshgrid(w/2,w/2,w/2,w/2,indexing='ij')),axis=0).ravel()
for index in (18,19):
 r=cells[index];c=Case.parse(r['input']);a,b,i,o=np.array(c.widths)[:,None]*z
 y=(c.rref+a)*(c.vout+b+o)/(c.vin-c.vout+i-o);mean=float(y@weights);s=float(np.sqrt(((y-mean)**2)@weights))
 h2.append({'cell':index,'independent_sd':s,'gum_u':r['gum_u_ohm'],'relative_error':r['gum_u_ohm']/s-1})
result={'h1_witnesses_recomputed':witness,'h2_independent':h2,'reciprocal_uniform_exact':{'mean':mu,'sd':sd},'production_quadrature':q,'mean_error':q['mean_ohm']-mu,'sd_error':q['sd_ohm']-sd}
print(json.dumps(result,indent=2));Path(__file__).with_name('legacy-audit.json').write_text(json.dumps(result,indent=2)+'\n')
assert witness==[0,3,8,11,16]
assert all(abs(r['relative_error'])<.02 for r in h2)
assert abs(q['sd_ohm']-sd)<1e-8
