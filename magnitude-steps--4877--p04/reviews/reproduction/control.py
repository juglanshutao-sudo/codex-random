"""Exact finite-n LR coverage by summing the negative-binomial sufficient statistic."""
import math
cutoff = 3.841458820694124
for n in (1,2,4,10,400):
    for width in (.10,.20,.50,1.0):
        q = 10**(-width)
        cover = []
        mass = []
        # n=400, width=.1 has almost no mass above 5000 (mean 1545).
        for s in range(5001):
            logp = (math.lgamma(s+n)-math.lgamma(s+1)-math.lgamma(n)
                    + n*math.log1p(-q) + s*math.log(q))
            p = math.exp(logp)
            mass.append(p)
            ll_true = n*math.log1p(-q)+s*math.log(q)
            ll_hat = n*math.log(n/(n+s)) + (s*math.log(s/(n+s)) if s else 0)
            if 2*(ll_hat-ll_true) <= cutoff:
                cover.append(p)
        assert abs(1-math.fsum(mass)) < 1e-10
        print(f'n={n:3d} delta={width:.1f} b=1 coverage={math.fsum(cover):.9f}')
