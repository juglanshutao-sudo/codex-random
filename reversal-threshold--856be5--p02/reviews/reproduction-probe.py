"""Independent reanalysis by /root/research_replication_final. Run from project root."""
import argparse
import csv
import gzip
import hashlib
import itertools
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

import numpy as np
from scipy.special import expit

args = argparse.ArgumentParser()
args.add_argument("main", type=Path)
args.add_argument("extra", type=Path)
args.add_argument("v1", type=Path)
a = args.parse_args()

for name in ("config.json", "summary.csv", "replicates.csv", "trials.csv.gz", "errors.png"):
    data = (a.main / name).read_bytes()
    frozen = (Path("demo/study") / name).read_bytes()
    print("current/V1 equal to bundled", name, data == frozen,
          (a.v1 / name).read_bytes() == frozen, hashlib.sha256(data).hexdigest()[:16])
    assert data == frozen == (a.v1 / name).read_bytes()
assert a.extra.read_bytes() == Path("evidence/v3/search-window.csv").read_bytes()

with (a.main / "replicates.csv").open() as f:
    records = [r for r in csv.DictReader(f)
               if float(r["threshold"]) == 7.5 and int(r["trials"]) == 40
               and float(r["step"]) == 1 and float(r["fit_multiplier"]) == 1]
cell = records[0]["cell"]
mixed = {}
with gzip.open(a.main / "trials.csv.gz", "rt") as f:
    selected = (r for r in csv.DictReader(f) if r["cell"] == cell)
    for rep, group in itertools.groupby(selected, lambda r: int(r["rep"])):
        mixed[rep] = [(float(t["level"]), int(t["correct"])) for t in group]
assert len(mixed) == len(records) == 300

# Infer reversals from changes between successive presented levels only.
# Fit a directly evaluated Bernoulli logistic grid, irrespective of the implementation.
offset = math.log((1/math.sqrt(2) - .5) / (.98 - 1/math.sqrt(2)))
def refit(sequence, lo, hi):
    grid = np.arange(round(lo*100), round(hi*100)+1) / 100
    levels, responses = np.array(sequence).T
    p = .5 + .48 * expit(.9 * (levels[:, None] - grid) + offset)
    ll = np.where(responses[:, None] == 1, np.log(p), np.log1p(-p)).sum(axis=0)
    return float(grid[ll.argmax()])

estimates = {bounds: [] for bounds in [(0, 8), (-2, 10), (-4, 12)]}
wins = []
revs = []
for row in records:
    seq = mixed[int(row["rep"])]
    shifts = [(x[0], np.sign(y[0] - x[0])) for x, y in zip(seq, seq[1:]) if x[0] != y[0]]
    turns = [second[0] for first, second in zip(shifts, shifts[1:]) if first[1] != second[1]]
    rev = statistics.mean(turns[2:])
    assert len(turns) == int(row["reversals"]) and math.isclose(rev, float(row["reversal_est"]))
    revs.append(rev)
    for bounds in estimates:
        estimates[bounds].append(refit(seq, *bounds))
    mle = estimates[0, 8][-1]
    assert abs(mle - float(row["mle_est"])) < 1e-12
    if abs(rev-7.5) < abs(mle-7.5):
        wins.append((int(row["seed"]), rev, mle))
with a.extra.open() as f:
    for row, ((lo, hi), vals) in zip(csv.DictReader(f), estimates.items(), strict=True):
        err = math.sqrt(statistics.mean((v-7.5)**2 for v in vals))
        assert abs(err-float(row["rmse"])) < 1e-12 and vals.count(hi) == int(row["upper"])
        print("independent window", lo, hi, "rmse", err, "upper", vals.count(hi))
print("trajectory reversal bias", statistics.mean(revs)-7.5, "reversal RMSE",
      math.sqrt(statistics.mean((v-7.5)**2 for v in revs)))
print("individual reversal wins", len(wins), "independently selected first outside README", next(w for w in wins if w[0] != 20263906))

with tempfile.TemporaryDirectory() as work:
    for seed, expected in [(17,"lower"),(2,"upper")]:
        dest = Path(work)/str(seed)
        subprocess.run([sys.executable,"-B","lab.py","trace","--seed",str(seed),"--trials","1",
                        "--slope","1e-12","--out",str(dest),"--no-plot"], check=True, capture_output=True)
        result = json.loads((dest/"result.json").read_text())
        print("weak slope single trial", seed, result["mle_status"], result["mle_est"])
        assert result["mle_status"] == expected

