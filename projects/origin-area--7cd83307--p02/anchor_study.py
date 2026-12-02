"""Reproduce the post-review cyclic-origin experiment from anchor-protocol.md."""
import argparse
from collections import defaultdict
from fractions import Fraction as Q
from pathlib import Path
from anchors import anchor_rows
from experiment import EXPONENTS, FAMILIES, specimen, write_csv


def study_cases():
    for family in FAMILIES:
        for seed in range(8):
            base = specimen(family,seed)
            for offset in (0,*(2**p for p in EXPONENTS)):
                yield family, f"seed={seed},offset={offset}", [(x+offset,y+offset) for x,y in base]
    for p in (48,50,52,54,56,58):
        n = 2**p
        for width in (1,3,5):
            for family, ring in (("close-pair",[(0,0),(n,n),(n,n+width)]),
                                 ("spaced",[(0,0),(n,n+width),(2*n,2*n+3*width)])):
                yield family, f"exp={p},width={width}", [(Q(x),Q(y)) for x,y in ring]


def run(out):
    out.mkdir(parents=True,exist_ok=True)
    data, summary = [], defaultdict(lambda:dict(rings=0, cyclic_positions=0, mixed=0, first_fail=0,
                                                medoid_fail=0, all_starts_fail=0))
    for family, case, ring in study_cases():
        for winding, oriented in (("ccw",ring),("cw",ring[:1]+ring[:0:-1])):
            cases = list(anchor_rows(oriented))
            for row in cases:
                data.append(dict(family=family, case=case, winding=winding, **row))
            counts = summary[family]
            fails = [r["total_fail"] for r in cases]
            assert all(f in (0,1) for f in fails)
            counts["rings"] += 1
            counts["cyclic_positions"] += len(cases)
            counts["mixed"] += min(fails) != max(fails)
            counts["all_starts_fail"] += min(fails)
            counts["first_fail"] += fails[0]
            counts["medoid_fail"] += next(r["total_fail"] for r in cases if r["medoid"])
    write_csv(out/"origins.csv",data)
    write_csv(out/"summary.csv",({"family":family,**values} for family,values in summary.items()))
    print(f"Wrote {len(data)} cyclic evaluations across {sum(c['rings'] for c in summary.values())} rings.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    run(parser.parse_args().out)
