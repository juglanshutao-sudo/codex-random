"""Run the frozen primary and challenge suites with independent trace audits."""
import argparse
import csv
import gzip
import json
from collections import Counter
from decimal import Decimal as D, localcontext
from pathlib import Path
from statistics import median

from cases import workloads
from ledger import METHODS, solve


def audit(case, result, calls):
    previous = None
    observed = {}
    assert result["calls"] == len(calls) == len(result["trace"]) <= result["budget"]
    for i, (x, event) in enumerate(zip(calls, result["trace"]), 1):
        assert i == event["call"] and x == event["x"]
        observed[x] = event["fx"]
        box = event["bracket"]
        if box is None:
            assert previous is None
            continue
        lo, hi = box["lo"], box["hi"]
        assert case.lo <= lo <= hi <= case.hi
        assert D.from_float(lo) <= case.root <= D.from_float(hi)
        assert abs(D.from_float(box["midpoint"])-case.root) <= D.from_float(box["radius"])
        assert lo in observed and hi in observed
        assert (lo == hi and observed[lo] == 0) or (observed[lo] < 0) != (observed[hi] < 0)
        if previous:
            assert previous[0] <= lo <= hi <= previous[1]
        previous = lo, hi
    assert result["certificate"] == result["trace"][-1]["bracket"]
    if result["status"] == "width":
        lo, hi = previous
        assert D.from_float(hi)-D.from_float(lo) <= D.from_float(result["tolerance"])
    if result["status"] == "exact":
        assert previous[0] == previous[1] and D.from_float(previous[0]) == case.root


def study(output):
    output.mkdir(parents=True, exist_ok=True)
    rows, traces = [], []
    with localcontext() as ctx:
        ctx.prec = 120
        for case in workloads():
            for method in METHODS:
                calls = []

                def measured(x):
                    calls.append(x)
                    return case.function(x)

                r = solve(measured, case.lo, case.hi, method=method)
                audit(case, r, calls)
                b = r["certificate"]
                rows.append(dict(case=case.id, family=case.family, group=case.group, method=method,
                                 calls=len(calls), status=r["status"], root=str(case.root), lo=b["lo"],
                                 hi=b["hi"], midpoint=b["midpoint"], width=b["width"], radius=b["radius"],
                                 midpoint_error=str(abs(D.from_float(b["midpoint"])-case.root)),
                                 last_sample_error=str(abs(D.from_float(calls[-1])-case.root))))
                traces.append(json.dumps(dict(case=case.id, **r), separators=(",",":"), allow_nan=False))
    with (output/"runs.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (output/"traces.jsonl.gz").open("wb") as f:
        with gzip.GzipFile(fileobj=f, filename="", mode="wb", mtime=0) as zipped:
            zipped.write(("\n".join(traces)+"\n").encode())

    summary = {}
    for group in ["primary", "affine", "quadratic", "exp", "challenge"]:
        summary[group] = {}
        for method in METHODS:
            selected = [r for r in rows if r["method"]==method and group in (r["family"],r["group"])]
            charged = [r["calls"] if r["status"] in {"width","exact"} else 128 for r in selected]
            summary[group][method] = dict(n=len(charged), median_charged=median(charged),
                                          max_calls=max(r["calls"] for r in selected),
                                          status=dict(sorted(Counter(r["status"] for r in selected).items())))
    primary = summary["primary"]
    saving = 1-primary["hybrid"]["median_charged"]/primary["bisection"]["median_charged"]
    summary.update(primary_saving=saving, registered_pass=saving>=.1, audited_runs=len(rows),
                   evaluated_samples=sum(r["calls"] for r in rows), invalid_enclosures=0)
    (output/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, default=Path("evidence"), help="directory for the CSV, traces and summary")
    args = p.parse_args()
    print(json.dumps(study(args.output), indent=2))
