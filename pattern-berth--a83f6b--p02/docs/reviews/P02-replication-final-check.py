import csv, collections, random, math, statistics
from fractions import Fraction
def read(p):
    with open(p) as f:return list(csv.DictReader(f))
group=collections.defaultdict(list)
for row in read('../v3/raw.csv'):
    small,large,best,n=map(int,(row['small'],row['large'],row['best_bins'],row['history_large']))
    fixed=max(small,large)
    keep=small*min(Fraction(1),Fraction(n,64-n) if n<64 else Fraction(1))
    marked=int(keep)
    hist=max(large,marked)+(small-marked+1)//2
    offline=max(large,(small+large+1)//2)
    expected=[fixed,hist,offline,fixed-offline,100*(best-fixed)/512,100*(fixed-hist)/512]
    keys=['fixed_bins','reserve_bins','offline','fixed_excess','fixed_vs_best','history_gain']
    assert expected==[float(row[k]) for k in keys]
    group[row['p_large'],row['order']].append(expected[-1])
for r in read('../v3/summary.csv'):
    v=group[r['p_large'],r['order']]
    rng=random.Random(8417)
    draws=sorted(sum(v[int(rng.random()*32)] for _ in range(32))/32 for _ in range(5000))
    def pct(p):
        pos=(len(draws)-1)*p;i=int(pos);return draws[i]*(1-(pos-i))+draws[i+1]*(pos-i)
    for key, expected in [('ci_low',pct(.025)),('ci_high',pct(.975)),('mean_history_gain',statistics.mean(v))]:
        assert abs(float(r[key])-expected)<1e-11
print('256 endpoints and 8 paired confidence intervals verified')
