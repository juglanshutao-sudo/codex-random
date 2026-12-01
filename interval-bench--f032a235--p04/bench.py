"""Read one table of old/new binomial counts and print each line's risk difference."""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np

from intervals import evaluate

FIELDS = ("line", "x0", "n0", "x1", "n1")


def read_counts(path):
    entries = []
    names = set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if reader.fieldnames is None or sorted(reader.fieldnames) != sorted(FIELDS):
            raise ValueError("CSV header must contain line,x0,n0,x1,n1 exactly once")
        for row in reader:
            line = (row["line"] or "").strip()
            if None in row or not line or line in names:
                raise ValueError(f"row {reader.line_num}: extra field, empty or duplicate line name")
            integers = []
            for key in FIELDS[1:]:
                token = (row[key] or "").strip()
                if not (token.isascii() and token.isdecimal()) or len(token) > 10:
                    raise ValueError(f"row {reader.line_num}: {key} must be a nonnegative integer")
                integers.append(int(token))
            x0, n0, x1, n1 = integers
            if not (0 <= x0 <= n0 and 0 <= x1 <= n1 and 1 <= n0 <= 1000000 and 1 <= n1 <= 1000000):
                raise ValueError(f"row {reader.line_num}: require 0 <= successes <= n and 1 <= n <= 1000000")
            names.add(line)
            entries.append((line, integers))
            if len(entries) > 1024:
                raise ValueError("supported line count is 1 through 1024")
    if not entries:
        raise ValueError("at least one data row required")
    return [row[0] for row in entries], np.array([row[1] for row in entries], dtype=np.int64).T


def estimates(path, choice):
    lines, (x0, n0, x1, n1) = read_counts(path)
    methods, (old, new) = evaluate(x0,n0,x1,n1,**choice)
    observed = x1/n1 - x0/n0
    point = {
        "borrow":new.mean-old.mean, "newcombe":observed,
        "jeffreys":(x1+.5)/(n1+1) - (x0+.5)/(n0+1),
        "agresti_caffo":(x1+1)/(n1+2) - (x0+1)/(n0+2),
        "pooled":np.full_like(observed, x1.sum()/n1.sum() - x0.sum()/n0.sum()),
    }
    for j, line in enumerate(lines):
        for method, (lo, hi) in methods.items():
            is_borrow = method == "borrow"
            yield dict(line=line, method=method, nominal=1-choice["alpha"] if is_borrow else .95,
                       observed=observed[j], estimate=point[method][j], lower=lo[j], upper=hi[j],
                       shift=point[method][j]-observed[j],
                       prior_n0=old.strength[j] if is_borrow else "",
                       prior_n1=new.strength[j] if is_borrow else "")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("counts", type=Path)
    args = parser.parse_args()
    try:
        choice = json.loads((Path(__file__).parent/"results/choice.json").read_text())
        rows = list(estimates(args.counts, choice))
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"interval-bench: {error}\n")
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0],lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: f"{v:.7f}" if isinstance(v,float) else v for k,v in row.items()})


if __name__ == "__main__":
    main()
