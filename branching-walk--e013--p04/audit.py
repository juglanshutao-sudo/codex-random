"""Independently read raw attempt rows and reconcile block and summary outputs."""
import csv
import gzip
from itertools import groupby
import json
from pathlib import Path
import sys


def check(condition, message):
    if not condition:
        raise ValueError(message)


def audit(folder):
    report = json.loads((folder/"results.json").read_text())
    parameters = report["parameters"]
    block_count = parameters["blocks"]
    budget = parameters["attempts_per_block"]
    with (folder/"blocks.csv").open() as f:
        blocks = list(csv.DictReader(f))
    expectations = [(n, m, b) for n in parameters["lengths"] for m in ("blind", "growth")
                    for b in range(block_count)]
    check(len(blocks) == len(expectations), "unexpected number of blocks")
    totals = {}
    compressed = folder/"attempts.csv.gz"
    with gzip.open(compressed, "rt") as raw:
        rows = csv.DictReader(raw)
        group_key = lambda r: (int(r["n"]), r["method"], int(r["block"]))
        for (key, group), expected, block in zip(groupby(rows, group_key), expectations, blocks, strict=True):
            check(key == expected == group_key(block), f"block order at {key}")
            n, method, _ = key
            count = total = squares = failures = 0
            for row in group:
                check(int(row["trial"]) == count, "missing trial")
                w, depth, outcome = int(row["weight"]), int(row["accepted_steps"]), row["outcome"]
                success = outcome == "success"
                if success:
                    check(depth == n and w > 0, "bad success")
                else:
                    check(0 <= depth < n and w == 0, "bad failure")
                    check(outcome == ("trap" if method == "growth" else "collision"), "bad outcome")
                if method == "blind" and success:
                    check(w == (4*3**(n-1) if n else 1), "bad blind weight")
                count += 1
                total += w
                squares += w*w
                failures += not success
            values = (count, total, squares, failures)
            names = ["count", "total", "squares", "failed"]
            check(count == budget and values == tuple(int(block[k]) for k in names), "bad moments")
            old = totals.get((n, method), (0, 0, 0, 0))
            totals[n, method] = tuple(a+b for a, b in zip(old, values))
    for row in report["results"]:
        for method in ("blind", "growth"):
            entry = row[method]
            count, total, squares, failures = totals[row["n"], method]
            check((count, total/count, failures) ==
                  (entry["attempts"], entry["estimate"], entry["failures"]), "bad summary")
            relative_variance = (count*squares-total**2)/(count*(count-1))/row["exact"]**2
            check(relative_variance == entry["rel_variance"], "bad relative variance")
    print(f'{sum(v[0] for v in totals.values()):,} attempt rows → '
          f'{len(blocks)} blocks → {len(report["results"])} lengths: OK')


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
