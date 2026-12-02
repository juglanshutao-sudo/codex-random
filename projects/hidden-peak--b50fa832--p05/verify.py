"""Validate row counts, accounting identities, and independent raw-record replays."""
import argparse
import csv
import gzip
from collections import Counter
from math import isclose
from pathlib import Path

from experiment import EXTRA, MATCHED, METHODS, TOL, trace
from families import CAPS

EXPECTED = {"primary":2000, "matrix":1536, "holdout":256, "stress":36, "control":4}


def verify(out):
    with gzip.open(out/"cases.csv.gz","rt") as f:
        cases={r["id"]:r for r in csv.DictReader(f)}
    assert Counter(r["split"] for r in cases.values())==EXPECTED
    counts=Counter()
    strata=Counter()
    pending={}
    fixed=set(("force-plain","force-scout32","midpoint","stratified"))
    replays=0
    # The case+cap group is contiguous, as are its plain/scout and matched methods.
    last=None
    methods=set()
    def check_group(group, seen):
        if group:
            i,cap=group
            want=(*METHODS,*EXTRA,*MATCHED) if cases[i]["split"]=="primary" and cap==129 else METHODS
            assert set(want)==seen, (group,seen)
    with gzip.open(out/"trials.csv.gz","rt") as f:
        for idx,row in enumerate(csv.DictReader(f)):
            i, cap, m, calls=row["id"], int(row["cap"]), row["method"], int(row["calls"])
            group=i,cap
            if group!=last:
                check_group(last,methods)
                methods=set()
                pending={}
                last=group
                strata[group]+=1
            assert m not in methods
            methods.add(m)
            c=cases[i]
            counts[c["split"]]+=1
            error=abs(float(c["truth"])-float(row["estimate"]))
            assert isclose(error,float(row["abs_error"]),abs_tol=1e-14)
            assert int(row["bad"])==(error>TOL)
            assert cap in CAPS and 0 < calls <= cap
            pending[m]=calls
            if m in fixed:
                assert calls==cap and row["status"]=="budget" and row["false_success"]==""
            elif "@" in m:
                assert calls==pending[m.split("@")[1]]
                assert row["status"]=="budget" and row["false_success"]==""
            else:
                assert row["status"] in ("budget","tolerance")
                assert (row["status"]=="tolerance")== (float(row["indicator"])<=TOL)
                assert int(row["false_success"])==(row["status"]=="tolerance" and error>TOL)
            if idx % 2503==0:
                t=trace(i,m,cap)
                assert isclose(t["result"]["estimate"],float(row["estimate"]),abs_tol=1e-15)
                assert len(t["samples"])==calls
                replays+=1
    check_group(last,methods)
    assert len(strata)==len(cases)*len(CAPS) and max(strata.values())==1
    assert sum(counts.values())==len(cases)*4*6+2000*7
    print("Cases:",dict(sorted(EXPECTED.items())))
    print("Trial rows:",sum(counts.values()),"across",len(strata),"complete case × cap groups")
    print("Replayed",replays,"ordered query traces against archived trial estimates and counts.")
    print("All budget, status, truth, matched-cost, identity and matrix checks passed.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("evidence"))
    verify(parser.parse_args().out)
