"""Exercise the two independent reviewers' reproductions through normal entry points."""
import csv
import json
import math
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent


def cli(*args):
    return subprocess.check_output([sys.executable, "-B", *map(str, args)], text=True, cwd=ROOT)


def ranks():
    cases = []
    for n, p, g in [(3, ".2", x) for x in (".8959999999999999", ".896", ".89600000000000000000001")] + [
            (3, ".1", ".7290000000000001"), (4, ".6", ".5248")]:
        cdfs = [sum(math.comb(n,k)*Fraction(p)**k*(1-Fraction(p))**(n-k) for k in range(r))
                for r in range(1, n+1)]
        expected = next(r for r, v in enumerate(cdfs, 1) if v >= Fraction(g))
        received = json.loads(cli("wilks.py", "plan", "--batches", n, "--content", p, "--confidence", g))
        assert received["rank"] == expected
        cases.append(dict(n=n, p=p, gamma=g, exact_cdfs=list(map(str, cdfs)), rank=expected, cli=received))
    return cases


def trials():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        cli("study.py", "--design", "60x3", "--rho", ".5000001", ".5000002", "--trials", 17, "--out", out)
        with (out/"rates.csv").open() as f:
            rows = [v for v in csv.DictReader(f) if v["method"]=="pooled_raw" and v["margin"]=="uniform"]
        result = []
        with np.load(out/"trial_orders.npz") as arrays:
            assert len(arrays.files) == len(rows) == 2
            assert not np.array_equal(*[arrays[r["cell"]] for r in rows])
            for row in rows:
                array = arrays[row["cell"]]
                hits = int(np.sum(array[:,0] >= .95))
                assert hits == int(row["hits"]) and array.shape == (17, 2)
                result.append(dict(rho=row["rho"], cell=row["cell"], shape=array.shape, hits=hits))
        return result


if __name__ == "__main__":
    data = json.loads(cli("wilks.py", "audit", "demo/rank-boundary.csv", "--position", "A", "--target", "latent",
                          "--rounding", "none", "--content", ".2", "--confidence", ".896"))
    assert data["upper_limit"] == "2"
    print(json.dumps(dict(rank_cases=ranks(), audit=data, separate_raw_arrays=trials()), indent=2))
