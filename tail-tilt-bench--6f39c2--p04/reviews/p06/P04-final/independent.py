"""Fixed-revision P04 check without importing the program's model or audit code."""
import gzip, json, math
from collections import Counter
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from pathlib import Path
ROOT=Path.cwd()
def read(name):
 return json.load(gzip.open(ROOT/'evidence'/(name+'.json.gz')))
def dec(f):
 return D(f.numerator)/f.denominator
def relative(a, b):
 return abs((a-b)/b) if b else abs(a-b)
def pmf(probs):
 coeff=[F(1)]
 # Group equal probabilities; binomial theorem gives the exact factor.
 for p,n in Counter(map(F,probs)).items():
  block=[math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(n+1)]
  out=[F(0)]*(len(coeff)+n)
  for i,t in enumerate(coeff):
   for j,u in enumerate(block):
    out[i+j]+=t*u
  coeff=out
 return list(map(dec,coeff))
with localcontext() as c:
 c.prec=1100
 boundary=read('boundary')
 inputs={a['name']:a['probabilities'] for a in json.loads(boundary['input_json'],parse_float=D)['cases']}
 for s in boundary['conditions']:
  probs=inputs[s['name']]
  n=len(probs)
  miss=dec((1-F(probs[0]))**n)
  hit=1-miss
  assert D(s['exact_miss'])==miss or relative(D(s['exact_miss']),miss)<D('1e-60')
  assert relative(1-D(s['exact_tail']),miss)<D('1e-60')
  expected=[hit*miss,(hit*miss/D(boundary['budget'])).sqrt()/hit,miss**boundary['budget'],miss]
  for arm in s['methods'].values():
   for key,want in zip(['variance_single','theory_rse','theory_zero','observed_bias'],expected):
    assert relative(D(arm[key]),want)<D('1e-60'),(s['name'],key)
  print('boundary', s['name'],n, 'miss='+format(miss,'.12E'),'rse='+format(expected[1],'.12E'))
max_theta=max_second=max_rel_variance=D(0)
old_ratios=[]
effects=[]
with localcontext() as c:
 c.prec=105
 for report in ['retrospective','optimal']:
  data=read(report)
  inputs=json.loads(data['input_json'],parse_float=D)
  dist={case['name']:pmf(case['probabilities']) for case in inputs['cases']}
  for cond in data['conditions']:
   mass=dist[cond['name']]
   n,k=len(mass)-1,cond['threshold']
   tail=sum(mass[k:])
   # M2=sum_i sum_(j>=k) pi_i*pi_j*a**(i-j), a=exp(theta).
   # Remove a^-n to obtain a polynomial with the sign of dM2/dtheta.
   co=[D(0)]*(2*n+1)
   for i,pi in enumerate(mass):
    for j,pj in enumerate(mass[k:],k):
     co[n+i-j]+=(i-j)*pi*pj
   def poly(a):
    out=D(0)
    for x in reversed(co):
     out=out*a+x
    return out
   left,right=D(1),D(2)
   while poly(right)<0:
    right*=2
   for _ in range(190):
    mid=(left+right)/2
    if poly(mid)<0: left=mid
    else: right=mid
   theta=((left+right)/2).ln()
   max_theta=max(max_theta,abs(theta-D(cond['methods']['optimal']['theta'])))
   for arm in cond['methods'].values():
    a=D(arm['theta']).exp()
    z=sum(p*a**i for i,p in enumerate(mass))
    second=z*sum(p/a**i for i,p in enumerate(mass[k:],k))
    variance=second-tail**2
    max_second=max(max_second,relative(D(arm['second_moment']),second))
    max_rel_variance=max(max_rel_variance,relative(D(arm['variance_single']),variance))
   if report=='retrospective' and cond['in_band']:
    bound=(n*tail/(1-tail)).sqrt()
    observed=D(cond['se_ratio'])
    assert observed<=bound<=D('.155')
    old_ratios.append(observed)
   if report=='optimal' and (k==8 or cond['in_band']):
    effects.append((cond['name'],k,format(100*D(cond['optimal_se_reduction']),'.10g')))
 assert max_theta<D('1e-22') and max_second<D('1e-57') and max_rel_variance<D('1e-52')
 print('thirty_optimum_max_abs_theta_error',max_theta)
 print('150_moment_max_rel_error',max_second)
 print('150_variance_max_rel_error',max_rel_variance)
 print('registered_ratio_range',min(old_ratios),max(old_ratios))
 print('holdout_sd_reduction_percent',effects)
