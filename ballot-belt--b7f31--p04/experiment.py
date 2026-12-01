"""Enumerate exactly the design in PREREG.md; outputs contain no runtime metadata."""
import csv
import gzip
import io
import json
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from belt import plan

SIZES = (12, 24, 48)
BETAS = tuple(map(Fraction, ("1/20", "1/10", "1/4")))
COLUMNS = ("N", "n", "D", "beta", "exact_cutoff", "binomial_cutoff",
           "exact_risk", "binomial_actual_risk", "binomial_predicted_risk")


def grid():
    for size in SIZES:
        for draw in range(1, size + 1):
            for defects in range(size + 1):
                for beta in BETAS:
                    yield (size, draw, defects, beta, *plan(size, draw, defects, beta))


def group(size, draw):
    if 4 * draw <= size:
        return "up_to_quarter"
    if 2 * draw <= size:
        return "quarter_to_half"
    return "over_half"


def write_study(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    groups = {g: {"count": 0, "different": 0, "same_risk_different_cutoff": 0,
                  "binomial_actual_higher": 0, "binomial_actual_lower": 0} for g in
              ("up_to_quarter", "quarter_to_half", "over_half")}
    counts = {"rows": 0, "exact_over_budget": 0, "binomial_over_budget": 0}
    largest = Fraction(0)
    worst = None
    with TemporaryDirectory(dir=directory) as temporary:
        temp = Path(temporary)
        with (temp / "paired.csv.gz").open("wb") as binary:
            with gzip.GzipFile(filename="", fileobj=binary, mode="wb", mtime=0) as compressed:
                with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream, \
                     (temp / "violations.csv").open("w", newline="") as failures:
                    pairs, fail = csv.writer(stream), csv.writer(failures)
                    pairs.writerow(COLUMNS)
                    fail.writerow(COLUMNS)
                    for row in grid():
                        size, draw, defects, beta, ce, cb, rh, rb, _ = row
                        pairs.writerow(row)
                        counts["rows"] += 1
                        counts["exact_over_budget"] += rh > beta
                        if rb > beta:
                            counts["binomial_over_budget"] += 1
                            fail.writerow(row)
                            if rb - beta > largest:
                                largest = rb - beta
                                worst = dict(zip(COLUMNS, map(str, row)))
                        if 0 < defects < size:
                            bucket = groups[group(size, draw)]
                            bucket["count"] += 1
                            bucket["different"] += ce != cb
                            bucket["same_risk_different_cutoff"] += (ce != cb and rh == rb)
                            bucket["binomial_actual_higher"] += rb > rh
                            bucket["binomial_actual_lower"] += rb < rh
        for bucket in groups.values():
            bucket["rate"] = str(Fraction(bucket["different"], bucket["count"]))
        high, low = (Fraction(groups[key]["rate"]) for key in ("over_half", "up_to_quarter"))
        summary = dict(counts, groups=groups, max_excess=str(largest),
                       worst_first_in_design_order=worst, high_minus_low=str(high-low),
                       H1_supported=counts["exact_over_budget"] == 0,
                       H2_supported=counts["binomial_over_budget"] == 0,
                       H3_supported=high > low)
        (temp / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        for name in ("paired.csv.gz", "violations.csv", "summary.json"):
            (temp / name).replace(directory / name)
    return summary
