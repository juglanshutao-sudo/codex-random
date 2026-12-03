"""Independent 40-digit pairwise regression. Run from the project root."""
import csv
from decimal import Decimal as D, getcontext
from itertools import combinations
from pathlib import Path
import sys

getcontext().prec = 40
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("evidence/hansen-v3")
with Path("examples/hansen.csv").open() as stream:
    acid = []
    for line, row in enumerate(csv.DictReader(stream), 2):
        v = D(row["acid_counts"]) / 800
        ph = D(row["pH"])
        if ph <= D("3.8"):
            acid.append((line, v, (100 + v) * 10 ** -ph))
assert [p[0] for p in acid] == list(range(20, 28))


def endpoint(entries):
    pairs = list(combinations(entries, 2))
    xy = sum((b[1]-a[1])*(b[2]-a[2]) for a,b in pairs)
    xx = sum((b[1]-a[1])**2 for a,b in pairs)
    return sum(v - y*xx/xy for _,v,y in entries) / len(entries)


base = endpoint(acid)
with (out/"points.csv").open() as stream:
    results = {int(p["source_line"]): p for p in csv.DictReader(stream)}
print("source_line endpoint_counts delta_counts delta_meq_L")
for target, _, _ in acid:
    reduced = endpoint([p for p in acid if p[0] != target])
    delta = reduced - base
    d_meq = delta * 1000 * D("1.60") * D("1.010") / 100
    outrow = results[target]
    assert abs(D(outrow["omit_endpoint_ml"]) - reduced) < D("1e-12")
    assert abs(D(outrow["omit_delta_meq_l"]) - d_meq) < D("1e-12")
    print(f"{target} {reduced*800:.6f} {delta*800:+.6f} {d_meq:+.8f}")
