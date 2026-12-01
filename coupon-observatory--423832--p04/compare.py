"""Compare the empirical trial means with their finite-multinomial expectations."""
import argparse
import csv
import gzip
import math
from collections import defaultdict
from pathlib import Path
from statistics import fmean, stdev
import sys

from finite_risk import moments
from observatory import METHODS, population


def compare(path, stream):
    cells = defaultdict(list)
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            cells[(row['family'], int(row['support']), int(row['n']))].append(row)
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(['family', 'support', 'n', 'method', 'metric', 'reps',
                     'exact', 'mc_mean', 'mc_se', 'mc_minus_exact'])
    for (family, support, n), rows in cells.items():
        probs = population(family, support)
        truths = [float(row['truth']) for row in rows]
        expected_truth = math.fsum(p * (1 - p) ** n for p in probs)
        metrics = [('oracle', 'mean_truth', expected_truth, truths)]
        for method in METHODS:
            errors = [float(r[method]) - truth for r, truth in zip(rows, truths)]
            bias, mse = moments(probs, n, method)
            metrics.extend([(method, 'bias', bias, errors),
                            (method, 'mse', mse, [e * e for e in errors])])
        for method, metric, exact, values in metrics:
            mean = fmean(values)
            se = stdev(values) / math.sqrt(len(values))
            writer.writerow([family, support, n, method, metric, len(values),
                             exact, mean, se, mean - exact])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', type=Path)
    args = parser.parse_args()
    compare(args.raw, sys.stdout)
