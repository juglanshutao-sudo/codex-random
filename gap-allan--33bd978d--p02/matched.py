"""Compare all three methods on the same replicates, after reporting attrition."""
import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path
from statistics import fmean

METHODS = ("contiguous", "hold", "compress")


def common_support(rows):
    records = defaultdict(dict)
    for r in rows:
        key = (r["noise"], r["loss"], int(r["tau_s"]), int(r["replicate"]))
        records[key][r["method"]] = (abs(float(r["estimate"])/float(r["reference"])-1)
                                      if r["estimate"] else None)
    groups = defaultdict(list)
    for (noise, loss, tau, _), errors in records.items():
        groups[noise, loss, tau].append(errors)
    for (noise, loss, tau), group in groups.items():
        common = [r for r in group if all(r[m] is not None for m in METHODS)]
        yield dict(noise=noise, loss=loss, tau_s=tau, matched_records=len(common),
                   total_records=len(group), **{
                       m+"_mean_abs_rel_error": fmean(r[m] for r in common) if common else ""
                       for m in METHODS})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=Path("evidence"))
    directory = parser.parse_args().directory
    with gzip.open(directory/"trials.csv.gz", "rt", newline="") as f:
        summary = list(common_support(csv.DictReader(f)))
    with (directory/"matched.csv").open("w", newline="") as f:
        output = csv.DictWriter(f, fieldnames=summary[0], lineterminator="\n")
        output.writeheader()
        output.writerows(summary)
