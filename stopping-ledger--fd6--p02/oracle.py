"""Enumerate all ordered bit strings with rational masses and Polya-urn likelihoods."""
import argparse
import csv
import itertools
import math
import sys
from fractions import Fraction as F
from functools import lru_cache


@lru_cache(maxsize=None)
def flags(n, s, p, alpha):
    weights = [math.comb(n,j)*p**j*(1-p)**(n-j) for j in range(n+1)]
    cp = min(sum(weights[:s+1]),sum(weights[s:])) < alpha/2
    # Exchangeable predictive product along the canonical path 1^s 0^(n-s).
    predictive = F(1)
    for j in range(n):
        same = j if j < s else j-s
        predictive *= F(2*same+1,2*(j+1))
    mix = alpha*predictive > p**s*(1-p)**(n-s)
    return cp,mix


def brute(p, alpha, looks):
    horizon = looks[-1]
    masses = [[F(0),F(0),F(0)] for _ in looks]
    for bits in itertools.product((0,1),repeat=horizon):
        s = sum(bits)
        weight = p**s * (1-p)**(horizon-s)
        decisions = [flags(n,sum(bits[:n]),p,alpha) for n in looks]
        firsts = [next((i for i,v in enumerate(decisions) if v[j]),None) for j in (0,1)]
        for j,i in enumerate(firsts):
            if i is not None:
                masses[i][j] += weight
        stop = firsts[0] if firsts[0] is not None else len(looks)-1
        if decisions[stop][1]:
            masses[stop][2] += weight
    return masses


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    writer = csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow(["p","alpha","looks","n","cp_first","mixture_first","mixture_at_cp_stop_mass"])
    for p in (F(0),F(1,10),F(1,2),F(9,10),F(1)):
        for looks in ([1,3,6],[2,4,6,8,10],list(range(1,11))):
            for n,row in zip(looks,brute(p,F(1,20),looks)):
                writer.writerow([p,"1/20"," ".join(map(str,looks)),n,*row])
