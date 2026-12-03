"""Independently recompute saved metrics from raw centered replication estimates."""
import csv
import gzip
import json
import math
import statistics
from pathlib import Path

root = Path(__file__).resolve().parent
for case in ("weight","rings"):
    summary = json.loads((root/case/"summary.json").read_text())
    with gzip.open(root/case/"estimates.csv.gz", "rt") as file:
        rows = list(csv.DictReader(file))
    mu = summary["centered_truth_mean"]
    methods = ("rss", "srs_equal", "srs_budget")
    losses = {m:[(float(row[m+"_centered"])-mu)**2 for row in rows] for m in methods}
    for col, label in (("srs_equal","equal_measure"),("srs_budget","equal_budget")):
        a,b = statistics.mean(losses["rss"]),statistics.mean(losses[col])
        se = statistics.stdev(x/a-y/b for x,y in zip(losses["rss"],losses[col])) / math.sqrt(len(rows))
        point = a/b
        lo,hi = (point*math.exp(sign*1.96*se) for sign in (-1,1))
        got = summary["ratios"][label]
        for actual,expected in zip((point,lo,hi),(got["estimate"],*got["ci95"])):
            assert math.isclose(actual,expected,rel_tol=1e-12)
        theory = summary["theoretical_"+label]
        assert abs(math.log(point/theory)) < 4*se
        print(case,label,len(rows),f"{point:.7f}",f"[{lo:.7f}, {hi:.7f}]",f"theory {theory:.7f}")
