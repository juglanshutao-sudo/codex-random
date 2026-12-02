"""V3 compliance-only comparison. Integrate out randomized output recoding."""
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from math import comb
from veil import ARMS, PREVALENCES, channel, outcomes, risk, write_rows


@lru_cache(maxsize=None)
def conditional_estimates(r,n,arm):
    """E[asymmetric clipped estimate | number of original Warner yeses]."""
    if arm not in ARMS[1:]:
        raise ValueError("choose one of the two asymmetric targets")
    b,a = channel(r,arm)
    target = [max(F(0), min(F(1), (F(y,n)-b)/(a-b))) for y in range(n+1)]
    table = []
    for y in range(n+1):
        # Thin either the y yeses or the n−y noes using fair coins.
        count, start = (y,0) if arm=='low-yes' else (n-y,y)
        mean = sum(comb(count,i) * target[start+i] for i in range(count+1)) / 2**count
        table.append(mean)
    return tuple(table)


def conditioned_risk(r,n,p,arm):
    b,a = channel(r,'warner')
    table = conditional_estimates(r,n,arm)
    return sum(w*(table[y]-p)**2 for y,w,_,_ in outcomes(n,p,F(0),b,a))


def comparisons():
    for r,n,p,arm in product((2,3,5),(1,4,16,64),PREVALENCES,ARMS[1:]):
        compliant = risk(r,n,p,F(0),arm)
        base = risk(r,n,p,F(0),'warner')
        mse = conditioned_risk(r,n,p,arm)
        q = base['response_yes']
        extra = (q if arm=='low-yes' else 1-q)/(n*(base['a']-base['b'])**2)
        if compliant['raw_mse']-base['raw_mse'] != extra or mse > compliant['clip_mse']:
            raise ArithmeticError("garbling identities failed")
        yield dict(R=r,n=n,p=p,arm=arm,warner_clip_mse=base['clip_mse'],
                   asymmetric_clip_mse=compliant['clip_mse'],conditional_warner_mse=mse,
                   conditional_variance_removed=compliant['clip_mse']-mse)


if __name__=='__main__':
    write_rows(comparisons())
