"""Reproduce the full-population sweep and primary first-hit histograms."""
from argparse import ArgumentParser
import csv
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from quorum import Design, METHODS, distributions, metrics


def settings():
    a = Fraction(1, 20)
    yield "primary", Design(24, 16, a, 1, 12)
    for step in (2, 4, 8, 24):
        yield f"spacing_{step}", Design(24, 16, a, step, 12)
    for alt in (13, 20, 24):
        yield f"alternative_{alt}", Design(24, alt, a, 1, 12)
    yield "odd_population", Design(15, 10, a, 1, 7)
    yield "larger_population", Design(40, 27, a, 1, 20)
    yield "alpha_one_tenth", Design(24, 16, Fraction(1, 10), 1, 12)


def write_tables(directory):
    directory.mkdir(parents=True, exist_ok=True)
    # Move only completed tables into place.
    with TemporaryDirectory(dir=directory) as tmp:
        stage = Path(tmp)
        with ((stage / "sweep.csv").open("w", newline="") as summary,
              (stage / "first_hits.csv").open("w", newline="") as times):
            out = csv.writer(summary, lineterminator="\n")
            hist = csv.writer(times, lineterminator="\n")
            out.writerow("setting N K0 K1 alpha step fixed_look true_K rule early_confirm false_confirm mean_draws".split())
            hist.writerow("true_K rule draw result complete_orders total_orders".split())
            for label, d in settings():
                for m in METHODS:
                    for k, counts in enumerate(distributions(d, m)):
                        early, mean = metrics(counts)
                        out.writerow([label, d.n, d.n // 2, d.alt, d.alpha, d.step, d.look,
                                      k, m, early, early if k <= d.n // 2 else 0, mean])
                        if label == "primary":
                            for t, count in enumerate(counts):
                                if count:
                                    hist.writerow([k, m, t, "census" if t == d.n else "confirm",
                                                   count, sum(counts)])
        for name in ("sweep.csv", "first_hits.csv"):
            (stage / name).replace(directory / name)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="directory for the two output tables")
    write_tables(parser.parse_args().out)
