import csv, math, random
from functools import cache
from statistics import mean
def rows(path):
    with open(path) as f:return list(csv.DictReader(f))
@cache
def moments(scale):
    # Sum probabilities at integer quantization cells as midpoint PMF, resolve tails through 50 means.
    q=(1-math.exp(-1/scale))*math.exp(-.5/scale)
    k=range(1,math.ceil(50*scale)+1)
    m=math.fsum(i*q*math.exp(-(i-1)/scale) for i in k)
    return m,math.fsum(i*i*q*math.exp(-(i-1)/scale) for i in k)-m*m
max_error=0
for r in rows('../theory/theory.csv'):
    ff,rf,mf,mr={'S':(2000,2000,4000,4000),'Q':(2000,2000,8000,2000),'F':(8000,2000,4000,4000)}[r['regime']]
    n=int(r['independent_pairs'])
    a,va=moments(mf/n); b,vb=moments(mr/n)
    values=((ff-rf+a-b)/2, ff+rf+a+b,math.sqrt(va+vb)/2,math.sqrt(va+vb))
    max_error=max(max_error,*[abs(x-float(r[k])) for k,x in zip(('rounded_bias_us','rounded_width_us','bias_sd_us','width_sd_us'),values)])
assert max_error < 1e-6
cluster=rows('../theory/clustered.csv')
for r in cluster:
    g=random.Random(int(r['seed'])); theta=g.randint(-50000,50000)
    x=[(2000+round(-8000*math.log1p(-g.random())),2000+round(-2000*math.log1p(-g.random()))) for _ in range(4)]
    f=min(a for a,b in x);rev=min(b for a,b in x)
    assert [theta,theta+(f-rev)/2,f+rev]==[int(r['truth']),float(r['intersection']),int(r['width'])]
print('13 theory rows; independent PMF maximum absolute difference', max_error)
print('256 correlated rows independently reconstructed; mean bias and width',mean(float(r['intersection'])-int(r['truth']) for r in cluster),mean(int(r['width']) for r in cluster))
