"""Independent A: integrate Ei analytically + tensor quadrature on X,Y,Eo,A.
Run from project root: python docs/reviews/research-a-v3/independent.py
"""
from pathlib import Path
import json,sys,hashlib,math
import numpy as np
from numpy.polynomial.legendre import leggauss
from decimal import Decimal,localcontext
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT));E=Path(__file__).parent
from bridge_ratio.calibration import evaluate
from bridge_ratio.model import Case,analyze
manifest=json.loads((E/'source-manifest.json').read_text());binding=[]
for f in manifest['files']:
 p=ROOT/f['path'];actual=hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
 if actual!=f['sha256']:binding.append({'path':f['path'],'actual':actual,'expected':f['sha256']})
def mass(c,interval,n):
 z,w=leggauss(n);w=w/2
 X,Y,EO,RR=np.meshgrid(z,z,z,z,indexing='ij')
 weight=w[:,None,None,None]*w[None,:,None,None]*w[None,None,:,None]*w[None,None,None,:]
 g,b,rho=[c['calibration'][k] for k in ('gain_halfwidth','offset_scale_V','rho')]
 hw=lambda k:c['errors'][k]['halfwidth']
 gain=1+g*X;off=b*(rho*X+math.sqrt(1-rho*rho)*Y)
 eo=hw('vout')*EO;rr=c['rref']+hw('rref')*RR
 numerator=rr*(gain*c['vout']+off+eo);base=gain*(c['vin']-c['vout'])-eo
 lo,hi=interval;low=numerator/hi-base;high=numerator/lo-base
 p=np.maximum(0,np.minimum(hw('vin'),high)-np.maximum(-hw('vin'),low))/(2*hw('vin'))
 return float(np.sum(weight*p))
rows=[]
for d in sorted((ROOT/'evidence/calibration').glob('*/input.json')):
 c=json.loads(d.read_text());saved=json.loads((d.parent/'case.json').read_text());rerun,_=evaluate(c)
 same=json.loads(json.dumps(rerun))==saved
 if d.parent.name=='pure':
  with localcontext() as ctx:
   ctx.prec=65
   vals=[Decimal(1000)*(1+Decimal('.19')*Decimal(k)/100)*Decimal('.9')/((1+Decimal('.19')*Decimal(k)/100)*Decimal('.1')) for k in range(-100,101)]
   err=max(abs(v-Decimal(9000)) for v in vals)
  rows.append({'name':'pure','rerun_identical':same,'independent_decimal_ratio_max_error_ohm':str(err),'full_variance':saved['gum_variance'],'diagonal_variance':saved['diagonal_variance'],'reported_mass':saved['reference']['mc']['mass']});continue
 rr,vi,vo=c['rref'],c['vin'],c['vout'];gap=vi-vo
 g,b,rho=[c['calibration'][k] for k in ('gain_halfwidth','offset_scale_V','rho')]
 a,ei,eo=[c['errors'][k]['halfwidth'] for k in ('rref','vin','vout')]
 cov=np.diag([a*a/3,ei*ei/3,eo*eo/3])
 cov[1,1]+=(vi*vi*g*g+b*b+2*vi*g*b*rho)/3
 cov[2,2]+=(vo*vo*g*g+b*b+2*vo*g*b*rho)/3
 cov[1,2]=cov[2,1]=(vi*vo*g*g+b*b+(vi+vo)*g*b*rho)/3
 var=(vo/gap)**2*a*a/3+(rr/gap)**2*b*b/3+(rr*vo/gap**2)**2*ei*ei/3+(rr*vi/gap**2)**2*eo*eo/3
 masses=[mass(c,saved['intervals_ohm']['mc'],n) for n in (20,32)]
 band=saved['reference']['mc']['band']
 rows.append({'name':d.parent.name,'rerun_identical':same,'covariance_max_abs_error':float(np.max(np.abs(cov-np.array(saved['covariance'])))),'independent_variance':var,'variance_relative_error':abs(var-saved['gum_variance'])/var,'mc_mass_quadrature_n20_n32':masses,'quadrature_difference':abs(masses[1]-masses[0]),'reference_band':band,'independent_mass_in_reference_band':band[0]<=masses[1]<=band[1]})
poles=[]
for label,wi,wo,li,lo in [('single_uniform',.2,0,'uniform','uniform'),('two_uniform',.1,.1,'uniform','uniform'),('uniform_triangular',.1,.1,'uniform','triangular'),('crossing',.3,0,'uniform','uniform')]:
 c=Case.parse({'rref':1000,'vin':1,'vout':.8,'errors':{'vin':{'halfwidth':wi,'distribution':li},'vout':{'halfwidth':wo,'distribution':lo}}});v=analyze(c)
 alpha=(1 if li=='uniform' else 2)+(0 if wo==0 else (1 if lo=='uniform' else 2))
 expected=[False,False] if label=='crossing' else [alpha>1,alpha>2]
 poles.append({'case':label,'endpoint_exponent':alpha,'reported_domain':v['domain'],'reported_mean_variance_exist':[v['mean_exists'],v['variance_exists']],'independent_expected':expected,'agrees':expected==[v['mean_exists'],v['variance_exists']]})
mean=4000*math.log(3)
result={'reviewer':'/root/research_a','implementation_participation':False,'source_mismatches':binding,'calibration':rows,'pole_checks':poles,'exact_bounded_single_voltage':{'quantiles_ohm':[800/(.3-.2*p) for p in (.025,.975)],'mean_ohm':mean,'sd_ohm':math.sqrt(800**2/(.1*.3)-mean**2)},'notes':['Quadrature refinement is not a certified integration bound.','V3 bands are per case across three methods, not a joint seven-case guarantee.','Pure gain atom has mass 1; C2 does not apply.']}
(E/'independent-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
assert not binding
assert all(r['rerun_identical'] for r in rows)
assert all(p['agrees'] for p in poles)
assert all(r.get('independent_mass_in_reference_band',True) for r in rows)
