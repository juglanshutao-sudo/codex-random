"""Audit persisted V3 demo CSVs with a separate fixed-effect GLS formulation."""
import argparse
import csv
import gzip
import json
from itertools import product
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent


def run(path):
    cfg = json.loads((ROOT/"demo/service.json").read_text())
    report = json.loads((path/"stress-summary.json").read_text())
    masks = {r["outage"]: set(map(tuple,r["removed"])) for r in
             json.loads((path/"outage-masks.json").read_text())}
    expected = set()
    for a,b in product(cfg["clusters"],repeat=2):
        if a >= b:
            continue
        for i,j in product(range(1,5),repeat=2):
            expected.add(frozenset([(a,i),(a,i+1),(b,j),(b,j+1)]))
    expected -= {frozenset(map(tuple,m)) for m in cfg["masks"].values()}
    assert len(masks)==95 and set(map(frozenset,masks.values()))==expected
    worst_error = 0.
    observed = {}
    for name, lost in masks.items():
        cells = [(c,t) for c in cfg["clusters"] for t in range(1,6) if (c,t) not in lost]
        v = np.array([[.08*(c==d)+(.92/20)*(i==j)
                       for j,(d,s) in enumerate(cells)] for i,(c,t) in enumerate(cells)])
        W = np.linalg.inv(v)
        z = np.array([[float(t==p) for p in range(1,6)] for _,t in cells])
        # Normal equations Schur complement, independent of production whitening.
        M = W-W@z@np.linalg.inv(z.T@W@z)@z.T@W
        for s in product(range(2,6),repeat=4):
            if sum(s)!=14 or max(map(s.count,s))>2:
                continue
            x = np.array([float(t>=s[cfg["clusters"].index(c)]) for c,t in cells])
            observed[(name,",".join(map(str,s)))] = max(0.,float(x@M@x))
    with (path/"outage-information.csv").open() as f:
        for row in csv.DictReader(f):
            exact = observed.pop((row["outage"],row["switch"]))
            worst_error = max(worst_error,abs(exact-float(row["information"])))
            assert int(row["people_remaining"]) == 320
    assert not observed and worst_error<1e-10
    assert report["H3_meets_90_percent"] is False
    assert abs(report["retention_fraction"]-.3528277635)<1e-8
    assert len(report["combined_minimax_tied_schedules"])==6
    with (path/"covariance-grid.csv").open() as f:
        grid=list(csv.DictReader(f))
    with gzip.open(path/"covariance-draws.csv.gz","rt") as f:
        draw=list(csv.DictReader(f))
    assert len(draw)==6000 and len(grid)==9
    for row in grid:
        key=f"error_rho{row['true_icc']}_decay{row['true_decay']}"
        values=np.array([float(r[key]) for r in draw])
        assert sum(abs(values)<=1.959963984540054*float(row["reported_se"]))==int(row["covered"])
        assert abs(values.std(ddof=1)-float(row["empirical_se"]))<1e-10
    assert report["covariance_sensitivity"]["H4_all_above_90_percent"] is False
    print(f"PASS: 95 unlisted masks, 3420 direct-GLS checks (largest absolute error {worst_error:.3g}), "
          "320 observations per plan, 6000 saved errors × 9 coverage counts, both failure witnesses.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results",type=Path)
    run(parser.parse_args().results)
