"""Stress the original iid interval rules with stationary two-state Markov data."""
import argparse
import csv
import math
from fractions import Fraction
import sys

from ledger import METHODS, decisions, schedule


def stress(p, rho, alpha, looks):
    if not 0 < p < 1 or not 0 < alpha < 1:
        raise ValueError("p and alpha must be strictly between zero and one")
    p_exact, rho_exact = Fraction(str(p)), Fraction(str(rho))
    q0 = (1-rho_exact)*p_exact
    q1 = q0 + rho_exact
    if not (0 <= q0 <= 1 and 0 <= q1 <= 1):
        raise ValueError("rho gives an invalid transition probability for this p")
    p, rho, q0, q1 = map(float, (p_exact, rho_exact, q0, q1))
    # Each row is indexed by last observed bit, then cumulative successes.
    live = {m: [[1-p, 0.], [0., p]] for m in METHODS}
    missed = dict.fromkeys(METHODS, 0.)
    for n in range(1, looks[-1]+1):
        if n in looks:
            for name, mask in zip(METHODS, decisions(n,p,alpha)):
                zeros, ones = live[name]
                for s, excluded in enumerate(mask):
                    if excluded:
                        missed[name] += zeros[s] + ones[s]
                        zeros[s] = ones[s] = 0.
        if n < looks[-1]:
            for name, (zeros, ones) in live.items():
                stay_zero = [(1-q0)*a + (1-q1)*b for a,b in zip(zeros,ones)]
                become_one = [q0*a + q1*b for a,b in zip(zeros,ones)]
                live[name] = [stay_zero + [0.], [0.] + become_one]
    for name, (zeros, ones) in live.items():
        if not math.isclose(missed[name] + math.fsum(zeros) + math.fsum(ones), 1., abs_tol=1e-11, rel_tol=0):
            raise ArithmeticError("unaccounted first-crossing probability")
    return dict(p=p, rho=rho, alpha=alpha, horizon=looks[-1], looks=len(looks),
                cp_ever=missed["cp"], mixture_ever=missed["mixture"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--p", type=Fraction, default=.5)
    cli.add_argument("--rho", nargs="+", type=Fraction, default=[-.5,0.,.25,.5,.75,.9,1.])
    cli.add_argument("--alpha", type=float, default=.05)
    cli.add_argument("--horizon", type=int, default=100)
    cli.add_argument("--first", type=int, default=10)
    cli.add_argument("--every", type=int, default=1)
    args = cli.parse_args()
    try:
        looks = schedule(args.horizon,args.first,args.every)
        rows = [stress(args.p,r,args.alpha,looks) for r in args.rho]
    except ValueError as exc:
        cli.error(str(exc))
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
