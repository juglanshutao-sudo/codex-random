"""Independent B V3 analytic CDF + conditional cubature audit."""
import copy,json,math,platform,sys
from pathlib import Path
from fractions import Fraction
import numpy as np,scipy
from numpy.polynomial.legendre import leggauss
from bridge_ratio.calibration import evaluate
p=Path('docs/reviews/research-b-v3-evidence');results=[]
print(json.dumps({'python':sys.version,'numpy':np.__version__,'scipy':scipy.__version__,'platform':platform.platform()}))
# New closed-form nonconstant law: rho=±1, R=R0+cX/(1+gX), X uniform[-1,1].
for rho in (-1.,1.):
 cfg={'rref':800.,'vin':2.,'vout':1.2,'calibration':{'gain_halfwidth':.4,'offset_scale_V':.015,'rho':rho}};r,draw=evaluate(cfg);R0=1200.;c=15*rho;g=.4
 def qfun(prob):
  x=2*prob-1 if c>0 else 1-2*prob;return R0+c*x/(1+g*x)
 def cdf(y):
  lower,upper=sorted((R0-c/(1-g),R0+c/(1+g)))
  if y<=lower:return 0.
  if y>=upper:return 1.
  z=(y-R0)/c;x=z/(1-g*z);return (x+1)/2 if c>0 else (1-x)/2
 exactq=[qfun(.025),qfun(.975)];mass={}
 for method,(lo,hi) in r['intervals_ohm'].items():
  exact=cdf(hi)-cdf(lo);band=r['reference'][method]['band'];assert band[0]<=exact<=band[1],(rho,method,exact,band);mass[method]=exact
 for q,band in zip(exactq,r['endpoint_bands_ohm']):assert band[0]<=q<=band[1],(q,band)
 expected_mean=R0+c/g*(1-math.atanh(g)/g);expected_var=c*c/(g*g)*(1/(1-g*g)-(math.atanh(g)/g)**2);se=math.sqrt(expected_var/len(draw));assert abs(np.mean(draw)-expected_mean)<5*se
 assert abs(r['gum_variance']-75.)<1e-12;out={'rho':rho,'exact_quantiles_ohm':exactq,'exact_mean_ohm':expected_mean,'exact_variance_ohm2':expected_var,'sample_mean_ohm':float(np.mean(draw)),'interval_masses':mass,'reported':r};results.append(out);(p/f'analytic-rho-{rho:g}.json').write_text(json.dumps(out,indent=2)+'\n');print('analytic gain-offset correlated law PASS',json.dumps({k:v for k,v in out.items() if k!='reported'}))
# Independent expected physical covariance from covariance(G,B), not production load matrix.
for path in sorted((p/'calibration').glob('out-*/case.json')):
 r=json.loads(path.read_text());cfg=r['input'];rr,vi,vo=(cfg[k] for k in ('rref','vin','vout'));g,b,rho=(cfg['calibration'][k] for k in ('gain_halfwidth','offset_scale_V','rho'));vG=g*g/3;vB=b*b/3;cGB=g*b*rho/3;a=cfg['errors']['rref']['halfwidth'];ei=cfg['errors']['vin']['halfwidth'];eo=cfg['errors']['vout']['halfwidth'];C=np.array([[a*a/3,0,0],[0,vi*vi*vG+2*vi*cGB+vB+ei*ei/3,vi*vo*vG+(vi+vo)*cGB+vB],[0,vi*vo*vG+(vi+vo)*cGB+vB,vo*vo*vG+2*vo*cGB+vB+eo*eo/3]]);np.testing.assert_allclose(C,r['covariance'],rtol=2e-14,atol=1e-18);assert abs(r['gain_offset_covariance']-cGB)<1e-18
 # Exact conditional CDF over output-readout error eliminates an indicator discontinuity.
 def masses(order):
  nodes,w=leggauss(order);w=w/2;Y=nodes[:,None,None];RR=(rr+a*nodes)[None,:,None];EI=(ei*nodes)[None,None,:];weights=w[:,None,None]*w[None,:,None]*w[None,None,:];vals={m:0. for m in r['intervals_ohm']}
  for x,wx in zip(nodes,w):
   gain=1+g*x;off=b*(rho*x+math.sqrt(1-rho*rho)*Y);den=gain*(vi-vo)+EI;num=RR*(gain*vo+off)
   for method,(lo,hi) in r['intervals_ohm'].items():
    def conditional(y):return np.clip(((y*den-num)/(y+RR)+eo)/(2*eo),0,1) if y>0 else np.zeros_like(num+den)
    vals[method]+=float(wx*np.sum(weights*(conditional(hi)-conditional(lo))))
  return vals
 low=masses(24);high=masses(40);delta=max(abs(low[k]-high[k]) for k in low);assert delta<.00035,(path,low,high)
 for method,value in high.items():
  band=r['reference'][method]['band'];assert band[0]-.00035<=value<=band[1]+.00035,(path,method,value,band)
 assert .94<high['mc']<.96;item={'case':path.parent.name,'conditional_quadrature24':low,'conditional_quadrature40':high,'max_order_delta':delta};results.append(item);print('mixed-case physical covariance and independent conditional cubature PASS',json.dumps(item))
# Units: convert V to mV with dimensionless gain/rho unchanged.
cfg=json.loads(Path('examples/affine-calibration.json').read_text());base,_=evaluate(cfg);scaled=copy.deepcopy(cfg);scaled['vin']*=1000;scaled['vout']*=1000;scaled['calibration']['offset_scale_V']*=1000
for key in ('vin','vout'):scaled['errors'][key]['halfwidth']*=1000
r,_=evaluate(scaled)
for name in ('gum_variance','physical_projection_variance'):np.testing.assert_allclose(base[name],r[name],rtol=5e-14)
for method in ('mc','gum','diagonal'):np.testing.assert_allclose(base['intervals_ohm'][method],r['intervals_ohm'][method],rtol=5e-14)
print('voltage-unit invariance including dimensionless gain and correlated offset PASS')
# New supported-boundary and ambiguous-input checks.
bad=[{'rref':1,'vin':1,'vout':.99,'calibration':{'gain_halfwidth':.5},'errors':{'vin':{'halfwidth':.005}}},{'rref':1,'vin':1,'vout':.5,'calibration':{'offset_scale_V':.5,'rho':0}},{'rref':1,'vin':1,'vout':.5,'errors':{'shared':{'halfwidth':0}}},{'rref':1,'vin':1,'vout':1-1e-15,'calibration':{'gain_halfwidth':.1}}];rejections=[]
for cfg in bad:
 try:evaluate(cfg)
 except ValueError as exc:rejections.append(str(exc))
 else:raise AssertionError(('invalid calibration accepted',cfg))
print('nonpositive support / ambiguous shared model / resolution guard PASS',json.dumps(rejections));(p/'independent-results.json').write_text(json.dumps({'checks':results,'rejections':rejections},indent=2)+'\n');print('ALL V3 INDEPENDENT CHECKS PASS')
