"""Run against an extracted P01 V1 directory. Output evaluation JSON on stdout."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "src"))
from rkm import estimate, staircase

with TemporaryDirectory() as folder:
    temp = Path(folder)
    with (temp / "sample.csv").open("w") as file:
        w = csv.writer(file)
        w.writerow(["id", "batch", "value", "limit", "status"])
        w.writerows([str(i), "high", 2, 2, "lt"] for i in range(99))
        w.writerow(["99", "low", .37, 0, "detect"])
    cli = subprocess.run([sys.executable, "src/analyze.py", temp / "sample.csv",
                          "--p", ".1", "--out", temp / "out"], cwd=root,
                         text=True, capture_output=True, check=True)
    example = json.loads(cli.stdout)
    with (temp / "out" / "steps.csv").open() as file:
        steps = list(csv.DictReader(file))
rng = np.random.default_rng(88031)
groups = {}
for _ in range(6000):
    x = rng.random(100)
    low = rng.random(100) < .01
    k = int(low.sum())
    high = np.where(low, 0., 2.)
    fit = estimate(staircase(np.maximum(x, high), low), .1)
    lo, hi = fit["ci95"]
    covered = lo <= .1 and (hi is None or hi >= .1)
    group = groups.setdefault(k, {"total": 0, "cover": 0, "singleton": 0})
    group["total"] += 1
    group["cover"] += int(covered)
    group["singleton"] += int(hi == lo)
print(json.dumps(dict(cli_report=example, cli_steps=steps, groups=groups,
                      report_limit_law={"L=0":.01,"L=2":.99}, true_quantile=.1,
                      prob_exactly_one=100*.01*.99**99,
                      coverage_upper_bound=1-100*.01*.99**99,
                      seed=88031, replicates=6000,
                      sampled_coverage=sum(v["cover"] for v in groups.values())/6000), indent=2))
