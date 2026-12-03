"""Compare per-input outcomes and relaxation work between two study archives."""
import argparse
import csv
import gzip
import json
from collections import Counter, defaultdict
from itertools import zip_longest
from pathlib import Path


def compare(left, right):
    fixed = ("family", "case", "n", "m", "arcs", "optimum", "baseline", "cycles",
             "witness", "translated", "affine", "dp_scans", "dp_updates")
    groups = defaultdict(Counter)
    with gzip.open(left / "raw.csv.gz", "rt") as a, gzip.open(right / "raw.csv.gz", "rt") as b:
        for lhs, rhs in zip_longest(csv.DictReader(a), csv.DictReader(b)):
            if lhs is None or rhs is None:
                raise ValueError("输入表长度不同")
            for key in fixed:
                if lhs[key] != rhs[key]:
                    raise ValueError(f"{lhs['family']}/{lhs['case']} 字段 {key} 不同")
            counts = groups[lhs["family"]]
            old, new = int(lhs["bf_scans"]), int(rhs["bf_scans"])
            direction = "equal" if old == new else ("lower" if new < old else "higher")
            counts[direction] += 1
            counts["global_scans"] += old
            counts["scc_scans"] += new
    return dict(identical_columns=fixed, rows_by_family=groups)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="逐行配对两种势算法的小图实验结果")
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.baseline, args.candidate), indent=2))
