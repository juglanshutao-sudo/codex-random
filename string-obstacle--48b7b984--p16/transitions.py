"""Exact load thresholds for h=(1,0,0), zero ends and four positive springs."""
import argparse
import csv
from fractions import Fraction as Q
import sys

from string_lab import Case, enumerate_sets, solve


def spike_rows(k):
    k0, a, b, c = k
    first = a*b/(a+2*b)
    second = a
    # Distinct positive probes on either side for every allowed stiffness.
    step = min(first,second-first)/8
    det = a*b+a*c+b*c
    cases = [("unloaded",Q(0)),("left_3",first-step),("touch_3",first),
             ("right_3",first+step),("left_2",second-step),("touch_2",second),
             ("right_2",second+step)]
    for label, q in cases:
        if q<=first:
            u2 = (a*(b+c)-(2*b+c)*q)/det
            u3 = (a*b-(a+2*b)*q)/det
        else:
            u2 = max(Q(0),(a-q)/(a+b))
            u3 = Q(0)
        u = [Q(0),Q(1),u2,u3,Q(0)]
        r = [k0+a*(1-u2)+q, a*(u2-1)+b*(u2-u3)+q, b*(u3-u2)+c*u3+q]
        case = Case((Q(0),Q(0)),k,(q,q,q),(Q(1),Q(0),Q(0)))
        result = solve(case)
        oracle = enumerate_sets(case)
        hull = result["envelope"]
        if not hull["kkt"] or not (u==hull["u"]==oracle["u"] and r==hull["r"]==oracle["r"]):
            raise ArithmeticError(f"closed form and equilibrium disagree at load {q}")
        yield dict(stiffness=" ".join(map(str,k)),probe=label,load=q,
                   threshold_3=first,threshold_2=second,u2=u2,u3=u3,
                   r1=r[0],r2=r[1],r3=r[2],state=" ".join(hull["state"]),
                   clip_kkt=result["clip"]["kkt"],certifying_masks=" ".join(map(str,oracle["certifying_masks"])))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--k",nargs=4,metavar=("K0","K1","K2","K3"),action="append",
                   help="four rational segment stiffnesses; repeat for paired comparisons")
    args=p.parse_args()
    groups=args.k or [["1","1","1","1"],["1","4","1/2","2"]]
    try:
        parsed=[tuple(Q(value) for value in group) for group in groups]
        if any(min(k)<=0 for k in parsed):
            raise ValueError("all four stiffnesses must be positive")
    except (ValueError,ZeroDivisionError) as exc:
        p.error(str(exc))
    rows=[row for k in parsed for row in spike_rows(k)]
    writer=csv.DictWriter(sys.stdout,fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__=="__main__":
    main()
