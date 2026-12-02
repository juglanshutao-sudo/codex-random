"""Integrity checks for the distributed default run and a fresh numeric smoke test."""
import argparse
from collections import Counter
from pathlib import Path

import mpmath as m

from analyze import read
from study import METHODS, sample


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    data=read(args.folder/"samples.csv")
    assert len(data)==2970, "default full sweep expected"
    pairs={}
    for r in data:
        key=tuple(r[k] for k in ("family","delay","offset","method","budget"))
        paths=pairs.setdefault(key,{})
        assert r["path"] not in paths
        paths[r["path"]]=r
        n=int(r["calls"])
        assert 0<=n<=int(r["budget"])
        assert r["status"] in ("analytic_boundary","analytic_support","numeric")
        if n:
            assert int(r["work_dps"])>0 and m.isfinite(m.mpf(r["estimate"]))
            assert n==int(r["budget"])-(r["method"]=="dehoog")
        else:
            assert r["zone"] in ("pre","front")
            assert m.mpf(r["scaled_abs_error"])==0
    for paths in pairs.values():
        a,b=paths["raw"],paths["shift"]
        assert a["truth"]==b["truth"] and a["peak"]==b["peak"]
        if m.mpf(a["delay"])==0:
            assert a["estimate"]==b["estimate"]
    cases=read(args.folder/"replay.csv")
    assert len(cases)==24
    for c in cases:
        if int(c["nodes"])==int(c["work_dps"]):
            assert m.mpf(c["relative_difference_to_reference"]) < m.mpf("1e-50")
    for method in METHODS:
        row=sample(("decay","1",".1",32,method,"shift"))
        assert m.mpf(row["scaled_abs_error"]) < m.mpf("1e-10")
    print(f"{len(data)} rows, {len(pairs)} matched pairs, {len(cases)} precision replays and 3 live smoke inversions verified")
    print(dict(Counter(r["status"] for r in data)))


if __name__=="__main__":
    main()
