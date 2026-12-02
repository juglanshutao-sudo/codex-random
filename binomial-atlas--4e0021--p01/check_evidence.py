"""Replay every recorded witness from the underlying count intervals using stdlib."""
import argparse
import csv
import gzip
import math
from pathlib import Path


def read_rows(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def check(folder):
    bounds = {}
    for row in read_rows(folder/"intervals.csv.gz"):
        key = row["confidence"], int(row["n"]), row["method"]
        ranges = bounds.setdefault(key, [])
        if len(ranges) != int(row["count"]):
            raise ValueError("count support is incomplete")
        ranges.append((float(row["lower"]),float(row["upper"])))
    if len(bounds) != 54:
        raise ValueError("study must contain 54 interval families")
    count, max_error = 0, 0.
    summaries = {}
    for row in read_rows(folder/"summary.csv"):
        key = row["confidence"], int(row["n"]), row["method"], row["domain"]
        summaries[key] = float(row["infimum"])
    observed = {}
    for row in read_rows(folder/"events.csv.gz"):
        key = row["confidence"], int(row["n"]), row["method"]
        n, p = key[1], float(row["p"])
        accepted = []
        for x,(lo,hi) in enumerate(bounds[key]):
            if row["kind"] == "left_limit":
                inside = lo < p <= hi
            elif row["kind"] == "right_limit":
                inside = lo <= p < hi
            else:
                inside = lo <= p <= hi
            if inside:
                accepted.append(x)
        evidence_range = ((int(row["first_count"]), int(row["last_count"]))
                          if row["first_count"] else (None,None))
        actual_range = (accepted[0],accepted[-1]) if accepted else (None,None)
        if actual_range != evidence_range:
            raise ValueError(f"count mismatch: {row}")
        direct = math.fsum(math.comb(n,x)*p**x*(1-p)**(n-x) for x in accepted)
        err = abs(direct-float(row["coverage"]))
        max_error = max(max_error, err)
        if err > 5e-13:
            raise ValueError(f"coverage error {err}: {row}")
        case = (*key, row["domain"])
        observed[case] = min(direct, observed.get(case, 1.))
        count += 1
    if observed.keys() != summaries.keys() or len(summaries) != 108:
        raise ValueError("case mismatch")
    if any(abs(value-summaries[key]) > 5e-13 for key,value in observed.items()):
        raise ValueError("witness minimum disagrees with summary")
    print(f"Replayed {count} event candidates in {len(summaries)} cases.")
    print(f"Maximum absolute difference against direct binomial summation: {max_error:.3g}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    check(parser.parse_args().directory)
