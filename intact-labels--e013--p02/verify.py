"""Recalculate stored counts with a direct non-matrix enumeration and audit reports."""
import argparse
import csv
import itertools
import json
import math
from pathlib import Path
import statistics

import numpy as np

from v0 import differences, tail


def audit(folder):
    checks = []
    info = json.loads((folder / "summary.json").read_text())
    with np.load(folder / "outcomes.npz") as saved:
        outcomes = saved["y"]
        assert np.array_equal(saved["rhos"], info["rhos"])
    with (folder / "trials.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    n = info["repetitions"]
    assert outcomes.shape == (len(info["rhos"]), n, 8, 2)
    assert len(rows) == n * len(info["rhos"])
    possible = list(itertools.combinations(range(8), 4))
    assert info["cluster_assignments"] == len(possible) and info["person_assignments"] == math.comb(16,8)
    for j, g in enumerate(info["strata"]):
        part = rows[j*n:(j+1)*n]
        assert j < len(info["rhos"]) and info["rhos"][j] == g["rho"]
        for i, row in enumerate(part):
            assert float(row["rho"]) == g["rho"] and int(row["rep"]) == i
            assert 0 <= int(row["assignment_index"]) < 70
            for key, total in (("cluster_tail",70), ("person_tail",12870)):
                count = int(row[key])
                assert 2 <= count <= total and count % 2 == 0
        for i in (0, n-1):
            row = part[i]
            means = [statistics.mean(v.tolist()) for v in outcomes[j,i]]
            group = possible[int(row["assignment_index"])]
            stat = dict(differences(means))[group]
            assert math.isclose(stat, float(row["observed_difference"]), abs_tol=1e-14)
            assert tail(means, stat) == int(row["cluster_tail"])
            assert tail(outcomes[j,i].ravel().tolist(), stat) == int(row["person_tail"])
            checks.append({"rho":g["rho"], "rep":i, "cluster_tail":int(row["cluster_tail"]),
                           "person_tail": int(row["person_tail"])})
        for key, a, b in (("matched", 2, 70), ("nominal", 1, 20)):
            assert info["thresholds"][key] == [a,b]
            c = [int(r["cluster_tail"])*b <= 70*a for r in part]
            p = [int(r["person_tail"])*b <= 12870*a for r in part]
            d = [right-left for left,right in zip(c,p)]
            for flags, method in ((c,"cluster"),(p,"person")):
                ref = g[key][method]
                assert sum(flags) == ref["count"] and statistics.mean(flags) == ref["rate"]
                # Wilson endpoints solve the inverted score-test quadratic.
                for endpoint in ref["ci95"]:
                    if 0 < endpoint < 1:
                        assert math.isclose((ref["rate"] - endpoint)**2,
                            3.8414588206941254 * endpoint * (1-endpoint) / n, abs_tol=1e-12)
            pd = g[key]["paired_difference"]
            mu = statistics.mean(d)
            assert (d.count(1),d.count(-1)) == (pd["only_person"],pd["only_cluster"])
            assert math.isclose(mu,pd["estimate"],abs_tol=1e-14)
            half = 1.959963984540054 * statistics.stdev(d) / math.sqrt(n)
            assert np.allclose([mu-half,mu+half],pd["ci95"],rtol=0,atol=1e-14)
    return checks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=Path("evidence/v1"))
    args = parser.parse_args()
    print(json.dumps({"direct_recomputations":audit(args.folder),"summary_reconciled":True},indent=2))
