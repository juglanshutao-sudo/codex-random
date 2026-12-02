"""Finite-sample threshold and aligned checkerboard, a separate follow-up study."""
import argparse
import json
import math
import statistics
import tempfile
from pathlib import Path

from orchard import components, stream_seed, theoretical_ratio
from study import METHODS, bootstrap_ratio, paired_design, write_rows

MASTER = 20261217
D = 2
BUDGETS = (2, 3, 4)
REPLICATES = 4096
RESAMPLES = 511


def crossover(n):
    return n*n / (n*n + n + 1)


def checker_ratio(n):
    if n < 2:
        raise ValueError("at least two points are required")
    c = -1/n if n % 2 else -1/(n-1)
    return 1 + (n-1)*c*c


def measure(points, keep_linear):
    n = len(points)
    equal_sign = sum((x >= .5) == (y >= .5) for x, y in points)
    measured = {"calls": n, "same_sign": equal_sign}
    if keep_linear:
        columns = zip(*(components(pt) for pt in points))
        measured["A"], measured["B"] = [math.fsum(col)/n for col in columns]
    return measured


def capture(n):
    rows = []
    for rep in range(REPLICATES):
        row = {"replicate": rep}
        for m, points in paired_design(MASTER, D, n, rep).items():
            row.update({f"{m}_{k}": v for k, v in measure(points, n == 4).items()})
        rows.append(row)
    return rows


def errors(rows, condition, share):
    output = []
    for row in rows:
        pair = {}
        for m in METHODS:
            if condition == "checker":
                # f takes values 1 and 3; the integral is 2.
                e = 2 * row[m + "_same_sign"] / row[m + "_calls"] - 1
            else:
                e = math.sqrt(1-share)*row[m + "_A"] + math.sqrt(share)*row[m + "_B"]
            pair[m + "_error"] = e
            pair[m + "_sqerr"] = e*e
        output.append(pair)
    return output


def summarize(rows, n, condition, share=None):
    pairs = errors(rows, condition, share)
    iid, lhs = [statistics.variance(row[m + "_error"] for row in pairs) for m in METHODS]
    seed = stream_seed(MASTER, "extension-ci", n, condition, share)
    lo, hi = bootstrap_ratio(pairs, RESAMPLES, seed)
    theory = checker_ratio(n) if condition == "checker" else theoretical_ratio(n, share)
    return {
        "model": condition, "d": D, "n": n, "share": "" if share is None else share,
        "repeats": len(pairs), "truth": 2, "iid_var": iid, "lhs_var": lhs,
        "ratio": lhs/iid, "ci_low": lo, "ci_high": hi, "theory_ratio": theory,
        "general_upper_bound": n/(n-1),
    }


def run(target):
    if target.exists():
        raise ValueError(f"output already exists: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        stage = Path(scratch) / "data"
        stage.mkdir()
        summary = []
        for n in BUDGETS:
            rows = capture(n)
            write_rows(stage / f"raw-n{n}.csv", rows[0].keys(), rows)
            summary.append(summarize(rows, n, "checker"))
            if n == 4:
                for share in (.60, crossover(n), .93):
                    summary.append(summarize(rows, n, "mixture", share))
        write_rows(stage / "summary.csv", summary[0].keys(), summary)
        manifest = {"master": MASTER, "d": D, "budgets": BUDGETS,
                    "replicates": REPLICATES, "resamples": RESAMPLES,
                    "design": "study.paired_design(master, d, n, replicate)",
                    "ci_seed": "stream_seed(master, 'extension-ci', n, model, share); None for checker",
                    "rows_per_budget": REPLICATES, "shares_n4": [.60, crossover(4), .93]}
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        stage.rename(target)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new output directory")
    target = parser.parse_args().output
    try:
        table = run(target)
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(f"{len(table)} conditions, {REPLICATES} replicates per budget -> {target}")
