"""Reproduce the registered experiment in a specified evidence directory."""
import argparse
import csv
from fractions import Fraction as Q
import json
from pathlib import Path
from statistics import median

from moments import analyze, source_sample


def summarize_cases(rows):
    med = {key: median(Q(x[key + "_abs"]) for x in rows)
           for key in ("raw", "balanced", "welford", "two_pass", "left")}
    a, b = med["raw"], med["balanced"]
    ratio = float(a/b) if b else ("infinity" if a else "undefined")
    return dict(cases=len(rows), median_abs={k:float(v) for k,v in med.items()},
                ratio_raw_balanced=ratio, ratio_at_least_100=bool(a >= 100*b and (a or b)),
                negative_raw=sum(x["raw"] < 0 for x in rows),
                negative_centered=sum(x[k] < 0 for x in rows for k in med if k != "raw"))


def study(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    summary = {}
    for offset in (0, 10**6, 10**9, 10**12):
        group = []
        for seed in range(12):
            source = source_sample(seed, 257, Q(offset))
            for order in ("sorted", "shuffled"):
                report = analyze(source, order, seed, 16)
                row = dict(offset=offset, seed=seed, order=order, n=report["n"],
                           chunk=16, reference_exact=report["reference_exact"],
                           storage_variance_delta_exact=report["storage_variance_delta_exact"])
                for method, metrics in report["methods"].items():
                    if metrics["status"] != "ok":
                        raise ArithmeticError(f"Nonfinite registered result: {offset}, {seed}, {order}, {method}")
                    row[method] = metrics["value"]
                    row[method + "_abs"] = metrics["absolute_exact"]
                group.append(row)
        rows.extend(group)
        stats = summarize_cases(group)
        stats["by_order"] = {order:summarize_cases([r for r in group if r["order"] == order])
                             for order in ("sorted", "shuffled")}
        summary[str(offset)] = stats

    with (out / "trials.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    edges = {}
    for name, xs in {
            "constant": [Q(10**12)] * 17, "two_point": [Q(-1),Q(1)],
            "sub_ulp": [Q(10**12), Q(10**12) + Q(1,10**6)],
            "tiny_scale": [Q(-1,10**12), Q(1,10**12), Q(0)],
            "singleton": [Q(5)], "empty": []}.items():
        try:
            report = analyze(xs, chunk=1)
        except ValueError as e:
            if len(xs) >= 2:
                raise
            edges[name] = {"expected_error": str(e)}
        else:
            if len(xs) < 2:
                raise AssertionError("undefined sample variance was accepted")
            edges[name] = report
    stable = all(v["negative_centered"] == 0 for v in summary.values())
    stable &= all(m["status"] == "ok" and m["value"] >= 0 for v in edges.values()
                  for k,m in v.get("methods", {}).items() if k != "raw")
    primary = stable and all(summary[str(i)]["ratio_at_least_100"] for i in (10**9, 10**12))
    for filename, value in (("summary.json", dict(primary_pass=primary, offsets=summary)),
                            ("edge_cases.json", edges)):
        (out / filename).write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    return primary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    print("Registered hypothesis:", "passed" if study(args.output) else "failed")
