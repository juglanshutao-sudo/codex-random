"""V0 oracle: enumerate every allowed path on a 5x5 synthetic corner."""
import itertools
import json
import numpy as np
from quilting import cut


def arm(e,k):
    h,w=e.shape
    paths=([k]+list(t) for t in itertools.product(range(w),repeat=h-k-1))
    return min(sum(int(e[r,c]) for r,c in enumerate(p,k)) for p in paths
               if all(abs(a-b)<=1 for a,b in zip(p,p[1:])))


def probe():
    rng=np.random.default_rng(651)
    gaps=[]
    for _ in range(100):
        e=rng.integers(0,100,(5,5))
        o=3
        expected=min(arm(e[:,:o],k)+arm(e[:o].T,k)-int(e[k,k]) for k in range(o))
        take,cost,_=cut(e,o,True,True)
        assert take[o:,o:].all() and cost==expected
        gaps.append(cut(e,o,True,True,True)[1]-cost)
    return {'corners':len(gaps),'oracle_mismatches':0,'minimum_savings':min(gaps),
            'maximum_savings':max(gaps),'mean_savings':sum(gaps)/len(gaps),'rng_seed':651}


if __name__=='__main__':
    print(json.dumps(probe(),indent=2))
