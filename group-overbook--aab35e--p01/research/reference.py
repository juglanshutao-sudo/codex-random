"""Independent SciPy/NumPy reference, optional."""
import csv
import sys
from functools import lru_cache

import numpy as np
from scipy.stats import betabinom, binom


@lru_cache(maxsize=8192)
def block(n,p,rho):
    k = np.arange(n+1)
    if n == 0 or rho == 0 or p in (0,1):
        return binom.pmf(k,n,p)
    if rho == 1:
        return np.array([1-p]+[0.]*(n-1)+[p])
    t = (1-rho)/rho
    return betabinom.pmf(k,n,p*t,(1-p)*t)


def distribution(sizes,p,rho):
    result = np.array([1.])
    for g in sizes:
        result = np.convolve(result,block(g,p,rho))
    return result


def loss(pmf,capacity,empty,excess):
    delta = np.arange(len(pmf))-capacity
    return float(pmf @ (empty*np.maximum(-delta,0)+excess*np.maximum(delta,0)))


if __name__ == "__main__":
    w = csv.writer(sys.stdout,lineterminator="\n")
    w.writerow(["rho","minimizers","min_loss","max_mass_error","max_mean_error"])
    for rho in (0,.05,.25,.5,.85):
        rows = []
        for n in range(34,61):
            q,r = divmod(n,5)
            pmf = distribution([5]*q+([r] if r else []),.84,rho)
            rows.append((n,loss(pmf,40,1,5),abs(pmf.sum()-1),abs(pmf@np.arange(n+1)-n*.84)))
        best = min(r[1] for r in rows)
        w.writerow([rho,"|".join(str(n) for n,v,_,_ in rows if np.isclose(v,best,rtol=1e-12,atol=0)),
                    f"{best:.10f}",f"{max(r[2] for r in rows):.3g}",f"{max(r[3] for r in rows):.3g}"])
