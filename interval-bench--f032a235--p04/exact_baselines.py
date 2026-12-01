"""Enumerate the finite count space without importing the simulation estimators."""
import argparse
import csv
from functools import lru_cache
from math import comb, hypot, sqrt
from pathlib import Path
from statistics import NormalDist

import numpy as np
from scipy.stats import beta

Z95 = NormalDist().inv_cdf(.975)
H = 512


def wilson_limits(x, n):
    """Quadratic roots of n*(p-x/n)^2 = z^2*p*(1-p)."""
    denom = 2*(n + Z95**2)
    numerator = 2*x + Z95**2
    width = Z95 * sqrt(Z95**2 + 4*x*(n-x)/n)
    return (numerator-width)/denom, (numerator+width)/denom


@lru_cache(maxsize=None)
def marginal_masses(x, n):
    return np.diff(beta.cdf(np.linspace(0,1,H+1), x+.5, n-x+.5))


def reference_endpoints(method, x0,n0,x1,n1):
    if method == "newcombe":
        d = x1/n1 - x0/n0
        l0,u0 = wilson_limits(x0,n0)
        l1,u1 = wilson_limits(x1,n1)
        return d-hypot(x1/n1-l1,u0-x0/n0), d+hypot(u1-x1/n1,x0/n0-l0)
    if method == "agresti_caffo":
        rates = [(x0+1)/(n0+2), (x1+1)/(n1+2)]
        error = sqrt(sum(p*(1-p)/(n+2) for p,n in zip(rates,(n0,n1))))
        d = rates[1]-rates[0]
        return max(-1,d-Z95*error), min(1,d+Z95*error)
    mass = np.convolve(marginal_masses(x1,n1), marginal_masses(x0,n0)[::-1])
    cdf = np.cumsum(mass)
    il, iu = np.searchsorted(cdf, [.025-1e-12,.975+1e-12])
    return max(-1,(il-H)/H), min(1,(iu-H+2)/H)


@lru_cache(maxsize=None)
def support(method, n0, n1):
    ends = [reference_endpoints(method,x0,n0,x1,n1)
            for x0 in range(n0+1) for x1 in range(n1+1)]
    return np.array(ends).reshape(n0+1,n1+1,2)


def binomial_weights(n,p):
    return np.array([comb(n,x)*p**x*(1-p)**(n-x) for x in range(n+1)])


def enumerate_cells(source, destination):
    with source.open() as f:
        rows=list(csv.DictReader(f))
    with destination.open("w",newline="") as f:
        fields = ("scenario line method states prob_mass exact_coverage sim_coverage "
                  "sim_minus_exact exact_mc_se z sim_lower sim_upper within_bounds "
                  "exact_width sim_width width_mc_se").split()
        writer=csv.DictWriter(f,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        for r in rows:
            name = r["method"]
            if name not in ("newcombe","agresti_caffo","jeffreys"):
                continue
            n0,n1=int(r["n0"]),int(r["n1"])
            p0,p1=float(r["p0"]),float(r["p1"])
            prob = np.outer(binomial_weights(n0,p0),binomial_weights(n1,p1))
            mass=float(prob.sum())
            if abs(mass-1)>2e-12:
                raise ArithmeticError("incomplete binomial mass")
            lo,hi = np.moveaxis(support(name,n0,n1),-1,0)
            hit = (lo<=p1-p0)&(p1-p0<=hi)
            exact = float(prob[hit].sum()/mass)
            width = float(np.sum(prob*(hi-lo))/mass)
            reps=int(r["reps"])
            mc_se=sqrt(exact*(1-exact)/reps)
            width_se=sqrt(float((prob*(hi-lo-width)**2).sum())/(mass*reps))
            delta=float(r["coverage"])-exact
            lower,upper=float(r["lower"]),float(r["upper"])
            writer.writerow(dict(scenario=r["scenario"],line=r["line"],method=name,
                                 states=prob.size,prob_mass=mass,exact_coverage=exact,
                                 sim_coverage=r["coverage"],sim_minus_exact=delta,
                                 exact_mc_se=mc_se,z=delta/mc_se if mc_se else "",
                                 sim_lower=lower,sim_upper=upper,
                                 within_bounds=int(lower-1e-12<=exact<=upper+1e-12),
                                 exact_width=width,sim_width=r["width"],width_mc_se=width_se))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cells",type=Path)
    parser.add_argument("destination",type=Path)
    args=parser.parse_args()
    enumerate_cells(args.cells,args.destination)
