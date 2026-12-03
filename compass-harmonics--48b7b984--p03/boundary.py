"""Probe the jump at an attainable exact tail for either harmonic statistic."""
import csv
from fractions import Fraction as F
from pathlib import Path

from compass import critical, null_tails, powers


def run(path):
    with path.open("w", newline="") as fp:
        out = csv.writer(fp)
        out.writerow("n statistic candidate candidate_tail delta alpha critical_ge actual_size power".split())
        for n, index, candidate in [(3,0,9),(3,1,3),(12,0,36),(12,1,8)]:
            tail = null_tails(n)[index]
            threshold = tail[candidate]
            for delta in (-F(1,4**(n+1)), F(0), F(1,4**(n+1))):
                alpha = threshold + delta
                cutoff = critical(tail, alpha)
                power = powers(n, alpha, ("3/4","1/8","0","1/8"))[index]
                out.writerow([n, ("D","A")[index], candidate, threshold, delta, alpha, cutoff,
                              tail.get(cutoff, F(0)), power])


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
