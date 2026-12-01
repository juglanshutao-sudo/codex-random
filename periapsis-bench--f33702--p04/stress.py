"""Post-confirmatory stress study: fixed M, sharper bisection bracket and subnormals."""
import argparse
import json
import math
from pathlib import Path
from statistics import median

from bench import inputs, measure, write_csv
from oracle import reference


def run(folder):
    rows = []
    for k in (8, 16, 24, 32, 40, 48, 53):
        e = 1 - 2.0 ** -k
        means = [10.0 ** -p for p in (1, 4, 8, 12, 16, 20, 24, 30, 40, 80, 160, 300)]
        for M in means + [math.ulp(0.0)]:
            ref = reference(e, M)
            for method in ("bisect", "tight"):
                rows.append(dict(k=k, **inputs(e, M), **measure(e, M, method, ref)))
    folder.mkdir(parents=True, exist_ok=True)
    write_csv(folder / "bracket_stress.csv", rows)
    report = {}
    for method in ("bisect", "tight"):
        group = [r for r in rows if r["method"] == method]
        report[method] = dict(cases=len(group),
                              limits=sum(r["status"] == "limit" for r in group),
                              median_evaluations=median(r["evaluations"] for r in group),
                              max_evaluations=max(r["evaluations"] for r in group),
                              min_mean_anomaly=math.ulp(0.0))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    print(json.dumps(run(parser.parse_args().out), indent=2))
