#!/usr/bin/env python3
"""Write a deterministic, per-target falsification audit."""
import argparse
import csv
import gzip
import io
import json
from collections import Counter
from pathlib import Path

from oracle import forward_histogram, replay, unrestricted_histogram
from ring import query
from transfer import boundary_counts, census_rows, repeated_product, witness


def check(ok, *context):
    if not ok:
        raise AssertionError(context)


def experiment(out):
    out.mkdir(parents=True, exist_ok=True)
    totals = Counter()
    with (out/"targets.csv.gz").open("wb") as raw, gzip.GzipFile(
            fileobj=raw, filename="", mode="wb", mtime=0) as gz, io.TextIOWrapper(
            gz, encoding="ascii", newline="") as text, (out/"groups.csv").open("w", newline="") as group_file:
        rows = csv.writer(text, lineterminator="\n")
        rows.writerow(("rule", "length", "target", "forward", "trace", "open_forward", "open",
                       "open_excess", "witness", "replay"))
        groups = csv.writer(group_file, lineterminator="\n")
        groups.writerow(("rule", "length", "zero", "one", "multiple", "closed_total", "open_total",
                         "inflated_targets", "false_possible"))
        for rule in range(256):
            for n in range(1, 7):
                forward = forward_histogram(rule, n)
                unrestricted = unrestricted_histogram(rule, n)
                degree = Counter()
                inflated = false_possible = closed_total = open_total = 0
                for target, closed, open_count in census_rows(rule, n):
                    check(closed == forward[target], "oracle", rule, target)
                    check(open_count == unrestricted[target], "open oracle", rule, target)
                    check(closed == forward[target[1:]+target[:1]], "rotation", rule, target)
                    path = witness(rule, target)
                    echoed = replay(rule, path) if path is not None else None
                    check((path is not None) == (closed > 0), "missing witness", rule, target)
                    check(path is None or echoed == target, "bad witness", rule, target)
                    if rule in (0, 255):
                        expected = (1 << n) if target == str(rule//255)*n else 0
                        check(closed == expected, "constant", rule, target)
                    if rule == 204:
                        check(path == target and closed == 1, "identity", target)
                    degree[closed] += 1
                    inflated += open_count > closed
                    false_possible += open_count > 0 and closed == 0
                    closed_total += closed
                    open_total += open_count
                    rows.writerow((rule, n, target, forward[target], closed, unrestricted[target],
                                   open_count, open_count-closed, path, echoed))
                check(closed_total == 1 << n and open_total == 1 << (n+2), "mass", rule, n)
                multiple = (1 << n)-degree[0]-degree[1]
                groups.writerow((rule, n, degree[0], degree[1], multiple, closed_total,
                                 open_total, inflated, false_possible))
                totals.update(targets=1 << n, groups=1, witnesses=(1 << n)-degree[0],
                              zero=degree[0], one=degree[1], multiple=multiple, inflated=inflated,
                              false_possible=false_possible, closed_total=closed_total, open_total=open_total)
    # Cross-check periodic powering against a separate forward enumeration at n=12.
    for rule in range(256):
        oracle = forward_histogram(rule, 12)
        for pattern, repeats in (("0", 12), ("1", 12), ("01", 6), ("0011", 3), ("101", 4)):
            closed, _ = boundary_counts(repeated_product(rule, pattern, repeats))
            check(closed == oracle[pattern*repeats], "power", rule, pattern)
            totals["power_vs_enumeration"] += 1
    for n in (1, 2, 999_999, 1_000_000):
        result = query(90, "0", n)
        check(result["closed"] == ("2" if n % 2 else "4"), "rule90-nullity", n)
        totals["analytic_rule90"] += 1
    with (out/"summary.json").open("w") as f:
        json.dump(dict(sorted(totals.items())), f, indent=2)
        f.write("\n")
    print(json.dumps(totals, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="directory for targets.csv.gz, groups.csv and summary.json")
    experiment(parser.parse_args().out)
