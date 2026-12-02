"""Post-review test of subcell square-wave discontinuities."""
import argparse
from fractions import Fraction as Q
from pathlib import Path

from experiment import METHODS, partition, store_csv
from ledger import integral, operator, transfer, widths


def means(edges, left, right):
    return tuple(max(Q(0), min(right, b) - max(left, a)) / (b - a)
                 for a, b in zip(edges, edges[1:]))


def run():
    for n in (4, 8, 16, 32):
        source = partition(n)
        for seed in (7, 29, 101):
            target = partition(n + 1, 45, seed)
            for j in range(8):
                left = Q(1, 4) + Q(j, 8*n)
                right = left + Q(1, 2)
                u, truth = means(source, left, right), means(target, left, right)
                for method in METHODS:
                    y = transfer(operator(source, target, method), u)
                    yield dict(n=n, seed=seed, phase=Q(j, 8), method=method,
                               mass_error=integral(widths(target), y) - (right-left),
                               shape_error=integral(widths(target), [abs(a-b) for a,b in zip(y, truth)]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    store_csv(parser.parse_args().output, list(run()))
