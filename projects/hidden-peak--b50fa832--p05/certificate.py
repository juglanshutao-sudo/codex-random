"""Sharp integral bounds from exact point samples of a Lipschitz function on [0,1]."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path


def integral_bounds(samples, slope_limit):
    limit = Fraction(slope_limit)
    if limit < 0:
        raise ValueError("slope limit must be nonnegative")
    nodes = sorted((Fraction(x), Fraction(y)) for x,y in samples)
    if len(nodes) < 2 or nodes[0][0] != 0 or nodes[-1][0] != 1:
        raise ValueError("include both endpoints of [0,1], with no nodes outside")
    trapezoid = Fraction()
    radius = Fraction()
    for (a,u),(b,v) in zip(nodes,nodes[1:]):
        width, rise = b-a, v-u
        if width == 0:
            raise ValueError(f"duplicate sample at {a}")
        if abs(rise) > limit*width:
            raise ValueError(f"observations on [{a},{b}] violate the supplied slope limit")
        trapezoid += width*(u+v)/2
        if limit:
            radius += (limit*limit*width*width-rise*rise)/(4*limit)
    return trapezoid-radius,trapezoid+radius


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("samples",type=Path,help="CSV columns x,fx as decimals or integer fractions")
    p.add_argument("--slope-limit",required=True,help="externally justified maximum |Δf/Δx|")
    args=p.parse_args()
    try:
        with args.samples.open(encoding="utf-8-sig",newline="") as source:
            rows=csv.DictReader(source)
            if rows.fieldnames != ["x","fx"]:
                raise ValueError("expected CSV header x,fx")
            lower,upper=integral_bounds(((r["x"],r["fx"]) for r in rows),args.slope_limit)
        print(f"infimum,{lower}\nsupremum,{upper}\nwidth,{upper-lower}")
    except (ValueError,TypeError,ZeroDivisionError,OSError) as exc:
        p.exit(2,f"certificate: {exc}\n")

if __name__=="__main__":
    main()
