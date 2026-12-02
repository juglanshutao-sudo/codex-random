"""V0 experiment: compare binary64 implementations against 90-digit arithmetic."""
import csv
from decimal import Decimal, localcontext
import math
import sys

from lmtd import logmean


def run(out):
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(("a_K", "b_K", "decimal_oracle_K", "naive_K", "stable_K", "naive_rel_error", "stable_rel_error"))
    with localcontext() as ctx:
        ctx.prec = 90
        for a, b in [(30., 30.), (30., math.nextafter(30., math.inf)),
                     (30., 30.0000000001), (80., 0.00001), (80., 1.e-80)]:
            x, y = Decimal.from_float(a), Decimal.from_float(b)
            oracle = x if x == y else (x-y)/(x.ln()-y.ln())
            naive = (a-b)/math.log(a/b) if a != b and a/b != 1.0 else None
            stable = logmean(a, b)
            def error(value):
                return float(abs(Decimal.from_float(value)/oracle-1))
            writer.writerow((a, b, str(oracle), naive, stable,
                             None if naive is None else error(naive), error(stable)))
            assert error(stable) < 1e-14


if __name__ == "__main__":
    run(sys.stdout)
