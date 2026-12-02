"""Audit continuous-phase bounds by enumerating accepted bin masses on a uniform mesh."""
import argparse
import csv
from fractions import Fraction
import math
from statistics import NormalDist
import sys
from phase_envelope import bounds

GAUSSIAN = NormalDist()
CRITICAL = GAUSSIAN.inv_cdf(.975)


def bin_probability(step, phase, method):
    """Independent closed-bin selection in units relative to truth; sum individual masses."""
    h, ph = Fraction(step), Fraction(phase)
    radius = Fraction(CRITICAL) + (h/2 if method=="expanded" else 0)
    edge = math.ceil(radius/h) + 1
    # Integer comparison avoids losing the exactly accepted point at h=2*c.
    scale = ph.denominator
    limit = radius * scale / h
    terms = []
    for k in range(-edge, edge+1):
        offset = k*scale - ph.numerator
        if abs(offset) <= limit:
            center = float(h*offset/scale)
            terms.append(GAUSSIAN.cdf(center+step/2) - GAUSSIAN.cdf(center-step/2))
    return math.fsum(terms)


def audit(step, method, mesh):
    target = bounds(step,method)
    rates = [bin_probability(step, Fraction(i,mesh), method) for i in range(mesh)]
    low, high = min(rates), max(rates)
    low_gap = low - target["coverage_infimum"]
    worst_mesh_error = step / (mesh*math.sqrt(2*math.pi))
    high_gap = target["coverage_maximum"] - high
    passed = -2e-14 <= low_gap <= worst_mesh_error+2e-14 and abs(high_gap) <= 2e-14
    return dict(step=step,method=method,mesh=mesh,mesh_min=low,mesh_max=high,
                argmin=rates.index(low)/mesh,argmax=rates.index(high)/mesh,
                min_minus_infimum=low_gap,maximum_minus_max=high_gap,
                allowed_mesh_error=worst_mesh_error,passed=passed)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mesh",type=int,default=2048,help="even number of phase samples")
    args=parser.parse_args()
    if args.mesh<2 or args.mesh%2:
        parser.error("mesh must be an even integer of at least 2")
    steps=(.25,.5,1.,2.,4.,1.37,3.93,2*CRITICAL)
    rows=[audit(step,method,args.mesh) for step in steps for method in ("inverse","expanded")]
    w=csv.DictWriter(sys.stdout,fieldnames=rows[0],lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return 0 if all(r["passed"] for r in rows) else 1


if __name__=="__main__":
    sys.exit(main())
