"""Exercise decimal text, exact sign classification and both negative-flow reports."""
import argparse
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
import tempfile

from pulse import read_event, write_csv
from routing import Reach, route


CASES = [
    ("3", ".2", "1.2"), ("3", ".1", ".6"), ("3", ".3", "4.2"),
    ("1.5", ".3", "2.1"), ("4", ".25", "6.00000000001"),
    ("1.5", ".3", "2.10000001"), ("3", ".2", "1.19999999999999999999"),
    ("3", ".2", "1.20000000000000000001"), ("1.5", ".3", "2.09999999999999999999"),
    ("1.5", ".3", "2.10000000000000000001"),
]


def probe():
    records = []
    with tempfile.TemporaryDirectory() as temp:
        src = Path(temp) / "in.csv"
        for k, x, d in CASES:
            src.write_text(f"time_h,in_m3_s\n0,0\n{d},1\n{2*Decimal(d)},0\n")
            dt, event = read_event(src)
            _, summary = route(Reach(k, x, dt), event)
            K, X, D = map(Fraction, (k, x, d))
            predicted = 2*K*X <= D <= 2*K*(1-X)
            records.append(dict(k=k, x=x, dt=d, predicted=predicted, **{
                field: summary[field] for field in ("positive_for_every_event",
                "first_negative_step", "first_strict_negative_step",
                "negative_reporting_threshold_m3_s", "minimum_m3_s")}))
    return records


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("csv", type=Path)
    args = p.parse_args()
    write_csv(args.csv, probe())
