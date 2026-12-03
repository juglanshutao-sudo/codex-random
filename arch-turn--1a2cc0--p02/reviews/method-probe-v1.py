"""Compare terminal Newton classifications to the strictly supercritical root."""
import sys
from decimal import Decimal, localcontext
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arch import Arch, load_sequence


def projected_load(x, r):
    y = r * (1-x)
    return 2*y*(1/(1+y*y).sqrt()-1/(1+r*r).sqrt())/r**3


def far_root(p, r):
    lo, hi = Decimal(2), Decimal(3)
    for _ in range(150):
        mid = (lo+hi)/2
        if projected_load(mid, r) < p:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def main():
    print("rise,load_increment,factor,target_minus_true_peak,status,segment,x,residual,unique_x")
    with localcontext() as ctx:
        ctx.prec = 60
        for rise in (.005, .075, .25):
            arch = Arch(rise)
            r = Decimal(str(rise))*2
            x_peak = 1-(((1+r*r)**(Decimal(1)/3)-1).sqrt()/r)
            for frac in (.250000000001, .27):
                row = load_sequence(arch, frac)[-1]
                target = Decimal.from_float(row["p"])
                excess = target-projected_load(x_peak, r)
                assert excess > 0
                print(rise, frac, row["fraction"], float(excess), row["status"],
                      row["segment"], row["x"], row["residual"], float(far_root(target, r)), sep=",")


if __name__ == "__main__":
    main()
