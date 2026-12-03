"""Optional independent numerical check of rational bounds (SciPy/HiGHS)."""
import argparse
import csv
from fractions import Fraction
from itertools import combinations
from pathlib import Path
from random import Random

import numpy as np
from scipy.optimize import linprog

from continuous import bound
from verify import verify_continuous


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path(__file__).with_name("evidence")/"lp-check.csv")
    args = parser.parse_args()
    rng = Random(7143)
    rows = []
    for n,k in [(5,2),(6,3),(7,3)]:
        potential = list(combinations(range(n),k))
        for _ in range(16):
            mask = rng.randrange(1,1 << len(potential))
            panels = [p for j,p in enumerate(potential) if mask & (1 << j)]
            m = len(panels)
            ids = [str(i) for i in range(n)]
            cert = bound(ids,panels,[1]*m)
            # HiGHS solves directly for normalized committee probabilities and
            # minimum t, using a different LP than the packing tableau.
            A = np.array([[int(i in p) for p in panels] for i in range(n)])
            result = linprog([0]*m+[-1], A_ub=np.column_stack((-A,np.ones(n))),
                             b_ub=np.zeros(n), A_eq=[[1]*m+[0]], b_eq=[1],method="highs")
            if not result.success:
                raise RuntimeError(result.message)
            value = -result.fun
            lo,hi = Fraction(cert["lower"]),Fraction(cert["upper"])
            verify_continuous(cert,ids,panels,Fraction(min(A.sum(axis=1)).item(),m))
            if lo != hi or abs(float(lo)-value)>1e-9:
                raise RuntimeError((n,k,mask,lo,hi,value))
            rows.append(dict(n=n,k=k,mask=mask,panels=m,rational=str(lo),highs=f"{value:.12f}"))
    with args.out.open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} 组合成委员会族的有理数最优值与独立的 HiGHS 结果相符，容差 1e−9。")


if __name__=="__main__":
    main()
