"""Cost decision and Monte Carlo evidence, from the archived project."""
from pathlib import Path
import csv, gzip, json, sys
from fractions import Fraction as F
from statistics import fmean
sys.path.insert(0,str(Path.cwd()))
import rank_measure
c = json.loads(Path('examples/uniform.json').read_text())
k,p = c['k'],F(1,4)
# Variance decomposition over rank: conditional first moments of uniform order stats.
means = [(1-p)*F(j,k+1)+p/2 for j in range(1,k+1)]
within = F(1,12)-sum((mu-F(1,2))**2/k for mu in means)
r = 12*within
print('independent theoretical equal-measure ratio', r)
for name in ('primary','expensive','perfect','random','singleton','pasture'):
    directory=Path('replay',name)
    s=json.loads((directory/'summary.json').read_text())
    mu=s['truth_mean']
    with gzip.open(directory/'estimates.csv.gz','rt') as f:
        rows = list(csv.DictReader(f))
    rss, equal, budget = [fmean((float(row[k])-mu)**2 for row in rows) for k in ['rss','srs_equal','srs_budget']]
    for n,t in [('equal_measure',rss/equal),('equal_budget',rss/budget)]:
        assert abs(t-s['ratios'][n]['estimate'])<1e-12
    print(name,len(rows),rss/equal,rss/budget)
for price in (F(5,8), F(313,500)):
    n=4*(120//(20+16*price))
    theory=r*F(24,n)
    continuous=r*(1+4*price/5)
    report,_=rank_measure.simulate(dict(c,screen_cost=str(float(price)),seed=232388))
    print('price',float(price),'RSS measurements',n,'discrete ratio exact',float(theory),'continuous',float(continuous),'simulated',report['ratios']['equal_budget'])
    assert report['counts']['rss_measured']==n
# Express the same discrete data in two different units of origin. Variance and
# differences to the true mean are invariant to this shift in exact arithmetic.
for offset in (0,10**16):
    values=[offset,offset+2]
    report,_=rank_measure.simulate(dict(c,population={'kind':'discrete','values':values},seed=515151))
    print('offset',offset,'true variance',report['truth_variance'],'MSE',report['methods']['rss']['mse'])
