"""Run the fixed protocol. Produce checkable per-trace and group results."""
import argparse
import csv
import hashlib
import io
import json
from collections import defaultdict
from pathlib import Path
from statistics import median, quantiles

from clock_sieve import FIELDS
from model import trace, twins
from sieve import PPM, anchored, coordinates, estimate, lower_hull, ols


def digest(pairs):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(FIELDS)
    writer.writerows(pairs)
    return hashlib.sha256(stream.getvalue().encode("ascii")).hexdigest()


def observations():
    conditions = [("rising", 600), ("steady", 600), ("falling", 600), ("rising", 60), ("floor", 600)]
    for scenario, span in conditions:
        for truth in (-40, 0, 40):
            for seed in range(1000, 1032):
                pairs = trace(seed, truth, scenario, span)
                points = coordinates(pairs)
                pilot = ols(points)
                row = dict(scenario=scenario, span_s=span, truth_ppm=truth, seed=seed, sha256=digest(pairs))
                row.update(ols=pilot*PPM, lp=lower_hull(points)*PPM)
                for name, windows, q in (("anchor", 12, .1), ("w6", 6, .1), ("w24", 24, .1),
                                         ("q0", 12, 0), ("q25", 12, .25)):
                    row[name] = anchored(points, pilot, windows, q)*PPM
                yield row


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["scenario"], row["span_s"], row["truth_ppm"])].append(row)
    for (scenario, span, truth), group in groups.items():
        for method in ("ols", "anchor", "lp", "w6", "w24", "q0", "q25"):
            signed = [row[method] - truth for row in group]
            errors = list(map(abs, signed))
            wins = sum(e < abs(r["ols"]-truth) for e, r in zip(errors, group))
            yield dict(scenario=scenario, span_s=span, truth_ppm=truth, method=method,
                       runs=len(group), wins_vs_ols=wins, median_ae=median(errors),
                       p90_ae=quantiles(errors, n=10, method="inclusive")[8], median_bias=median(signed))


def write_csv(path, rows):
    with path.open("w", encoding="ascii", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def study(output):
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise ValueError("use a new or empty output directory")
    rows = list(observations())
    summary = list(summarize(rows))
    write_csv(output/"runs.csv", rows)
    write_csv(output/"summary.csv", summary)
    primary = {(r["truth_ppm"], r["method"]): r for r in summary if r["scenario"] == "rising" and r["span_s"] == 600}
    checks = {}
    for truth in (-40, 0, 40):
        est = primary[truth, "anchor"]
        checks[truth] = est["median_ae"] <= min(2, primary[truth, "ols"]["median_ae"]/2) and est["wins_vs_ols"] >= 26
    a, b, delays = twins()
    twin_ok = a == b and min(min(d) for d in delays) >= 0
    report = dict(traces=len(rows), primary_by_truth_ppm=checks, h1_supported=all(checks.values()),
                  h2_equal_and_nonnegative=twin_ok, twin_sha256=[digest(a), digest(b)],
                  twin_estimates_ppm=estimate(a))
    (output/"verdict.json").write_text(json.dumps(report, indent=2)+"\n", encoding="ascii")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(study(args.output), indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
