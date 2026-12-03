"""Fixed-node Talbot precision replay; independent of mpmath.invertlaplace."""
import argparse
import csv
from pathlib import Path

import mpmath as m

from study import transform, truth


def replay(family, delay, offset, nodes, dps):
    # Reround the input, nodes, F(s), weights, and sum at each target precision.
    with m.workdps(dps):
        a, u = m.mpf(delay), m.mpf(offset)
        t, r = a+u, m.mpf(2)*nodes/5
        contributions, exponents = [], []
        for k in range(nodes):
            if k == 0:
                z, v = r, m.mpf(".5")
            else:
                theta = m.pi*k/nodes
                cot = m.cot(theta)
                z = r*theta*(cot+1j)
                v = 1+1j*(theta*(1+cot*cot)-cot)
            s = z/t
            term = 2/(5*t)*v*m.exp(z)*m.exp(-a*s)*transform(family, s)
            contributions.append(term)
            exponents.append(u*s.real/m.log(10))
        value = m.fsum(x.real for x in contributions)
        gain = m.fsum(abs(x) for x in contributions)
        return value, gain, max(exponents)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    m.mp.dps = 350
    fields = ("family","delay","offset","nodes","work_dps","estimate","abs_error",
              "gain","relative_sum_condition","max_log10_exp","mpmath_reference",
              "relative_difference_to_reference")
    with (args.out/"replay.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        for a, u in [("1", "-.1"), ("1", ".01"), ("0", "1")]:
            for nodes in (64, 128):
                ref = m.invertlaplace(lambda s:m.exp(-m.mpf(a)*s)*transform("decay", s),
                                      m.mpf(a)+m.mpf(u), method="talbot", degree=nodes)
                for digits in (16,32,64,128):
                    value,gain,expo = replay("decay", a, u, nodes, digits)
                    numbers = (value, abs(value-truth("decay",m.mpf(u))), gain,
                               gain/abs(value) if value else m.inf, expo, ref,
                               abs(value-ref)/max(1,abs(ref)))
                    writer.writerow(("decay",a,u,nodes,digits,*(m.nstr(x,16) for x in numbers)))
    print("24 fixed-node precision comparisons →", args.out/"replay.csv")


if __name__ == "__main__":
    main()
