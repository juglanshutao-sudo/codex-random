"""Reconstruct trial summaries and the preregistered decision without the sampler."""
import csv
from collections import defaultdict
import gzip
import hashlib
from itertools import groupby
import json
import math
from pathlib import Path
import random
import sys


def check(condition, message):
    if not condition:
        raise ValueError(message)


def check_value(observed, expected, name):
    if expected is None:
        matches = observed is None
    elif isinstance(expected, float):
        matches = isinstance(observed, (int, float)) and math.isclose(observed, expected,
                                                                     rel_tol=1e-12, abs_tol=1e-14)
    else:
        matches = observed == expected
    check(matches, f"{name}: stored {observed!r}, reconstructed {expected!r}")


def read_trials(folder, lengths, num_blocks, budget):
    with (folder/"blocks.csv").open() as f:
        blocks = list(csv.DictReader(f))
    expectations = [(n, m, b) for n in lengths for m in ("blind", "growth") for b in range(num_blocks)]
    check(len(blocks) == len(expectations), "unexpected number of blocks")
    moments = defaultdict(list)
    with gzip.open(folder/"attempts.csv.gz", "rt") as raw:
        rows = csv.DictReader(raw)

        def group_key(row):
            return int(row["n"]), row["method"], int(row["block"])

        for (key, group), expected, block in zip(groupby(rows, group_key), expectations, blocks, strict=True):
            check(key == expected == group_key(block), f"block order at {key}")
            n, method, _ = key
            maximum = 4*3**(n-1) if n else 1
            count = total = squares = failures = 0
            for row in group:
                check(int(row["trial"]) == count, "missing trial")
                w, depth, outcome = int(row["weight"]), int(row["accepted_steps"]), row["outcome"]
                success = outcome == "success"
                if success:
                    check(depth == n and 0 < w <= maximum, "bad success")
                else:
                    check(0 <= depth < n and w == 0, "bad failure")
                    check(outcome == ("trap" if method == "growth" else "collision"), "bad outcome")
                if method == "blind" and success:
                    check(w == maximum, "bad blind weight")
                count += 1
                total += w
                squares += w*w
                failures += not success
            values = (count, total, squares, failures)
            names = ["count", "total", "squares", "failed"]
            check(count == budget and values == tuple(int(block[k]) for k in names), "bad moments")
            moments[n, method].append(values)
    return moments


def variance(blocks):
    count, weight, square, _ = map(sum, zip(*blocks))
    return (count*square-weight**2)/(count*(count-1))


def lower_quantile(left, right, seed, n):
    # Equivalent to uniform-with-replacement choices. Do not import the experiment's
    # selection, pooling, bootstrap, reduction, or decision implementations.
    seed_bytes = hashlib.sha256(f"{seed}|bootstrap|{n}".encode("ascii")).digest()
    rng = random.Random(int.from_bytes(seed_bytes, "big"))
    size = len(left)
    sample = []
    for _ in range(5000):
        a = [left[int(rng.random()*size)] for _ in range(size)]
        b = [right[int(rng.random()*size)] for _ in range(size)]
        denominator = variance(a)
        if denominator == 0:
            return None
        sample.append(1-variance(b)/denominator)
    sample.sort()
    return sample[124]  # 125th order statistic among 5000 draws


def audit(folder):
    report = json.loads((folder/"results.json").read_text())
    p = report["parameters"]
    lengths, groups, budget = p["lengths"], p["blocks"], p["attempts_per_block"]
    check(p["bootstrap_resamples"] == 5000, "bootstrap_resamples")
    check(len(lengths) == len(set(lengths)), "repeated length")
    check([r["n"] for r in report["results"]] == lengths, "missing or unexpected result length")
    moments = read_trials(folder, lengths, groups, budget)
    with (Path(__file__).parent/"data/square.csv").open() as f:
        known = {int(r["n"]): int(r["count"]) for r in csv.DictReader(f)}
    bounds = []
    for row in report["results"]:
        n = row["n"]
        truth = known[n]
        check_value(row["exact"], truth, f"exact n={n}")
        for method in ("blind", "growth"):
            blocks = moments[n, method]
            count, total, _, failures = map(sum, zip(*blocks))
            mean = total/count
            values = dict(attempts=count, failures=failures, estimate=mean, rel_error=mean/truth-1,
                          failure_rate=failures/count, rel_variance=variance(blocks)/truth**2)
            for field, expected in values.items():
                check_value(row[method][field], expected, f"{field} {method} n={n}")
        left, right = moments[n, "blind"], moments[n, "growth"]
        denominator = variance(left)
        gain = 1-variance(right)/denominator if denominator else None
        check_value(row["reduction"], gain, f"reduction n={n}")
        bound = lower_quantile(left, right, p["seed"], n) if n in (14, 24) else None
        check_value(row["lower"], bound, f"lower n={n}")
        if n in (14, 24):
            bounds.append(bound)
    fixed = set(lengths) == {0, 3, 4, 8, 14, 24} and (groups, budget, p["seed"]) == (24, 1024, 20261202)
    decision = "探索参数，不执行预登记判定"
    if fixed:
        decision = "通过，两处下界均达到 50%" if all(b is not None and b >= .5 for b in bounds) else "未通过"
    check_value(report["decision"], decision, "decision n=14,24")
    print(f'{groups*budget*len(moments):,} attempt rows → {groups*len(moments)} blocks → '
          f'{len(lengths)} lengths: OK; independent bootstrap and decision: {decision}')


if __name__ == "__main__":
    try:
        audit(Path(sys.argv[1]))
    except (ValueError, KeyError) as error:
        sys.exit(f"audit failed: {error}")
