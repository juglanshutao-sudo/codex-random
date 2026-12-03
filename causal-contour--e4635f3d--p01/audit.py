"""Recompute the archived errors and registered holdouts using decimal arithmetic."""
import argparse
import csv
import math
from collections import defaultdict
from decimal import Decimal, MAX_EMAX, MIN_EMIN, localcontext
from pathlib import Path


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def verify(value, recorded, tolerance):
    if abs(value-recorded) > abs(value)*tolerance:
        raise ValueError(f"recomputed {value:.15E} vs recorded {recorded:.15E}")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    args=cli.parse_args()
    rows=read(args.folder/"samples.csv")
    groups=defaultdict(list)
    zero=0
    with localcontext() as context:
        context.prec=max(100, 2*max(int(row["budget"]) for row in rows)+100,
                         max(len(Decimal(row["delay"]).as_tuple().digits) for row in rows)+100)
        context.Emax,context.Emin=MAX_EMAX,MIN_EMIN
        for row in rows:
            value,truth,scale=map(Decimal,(row["estimate"],row["truth"],row["peak"]))
            error=abs(value-truth)/scale
            verify(error,Decimal(row["scaled_abs_error"]),Decimal("1e-18"))
            if error==0:
                zero+=1
            if row["zone"]=="post":
                key=row["budget"],row["split"],row["method"],row["path"]
                groups[key].append(error)
        verdicts=read(args.folder/"holdout.csv")
        for row in verdicts:
            p=[]
            for path,field in [("raw","baseline_p90"),("shift","shift_p90")]:
                xs=sorted(groups[row["budget"],row["split"],row["speed_baseline"],path])
                x=xs[math.ceil(9*len(xs)/10)-1]
                verify(x,Decimal(row[field]),Decimal("1e-9"))
                p.append(x)
            verify(p[0]/p[1],Decimal(row["improvement"]),Decimal("1e-9"))
    print(f"Decimal recomputation: {len(rows)} errors, {zero} exact zeros, "
          f"{len(verdicts)} registered P90 pairs and ratios")


if __name__=="__main__":
    main()
