"""Report means of paired differences. The seed is the unit of replication."""
import argparse
import csv
from itertools import groupby
from pathlib import Path
from statistics import mean
from backfill import write_csv


def summarize(directory):
    with (directory / 'runs.csv').open() as f:
        rows = list(csv.DictReader(f))
    output = []
    for keys, repeats in groupby(rows, lambda r: (r['load'], r['wide_share'], r['limit_factor'])):
        repeats = list(repeats)
        for metric in ('util', 'mean_wait', 'p95_wait', 'narrow_p95', 'wide_p95', 'narrow_util', 'wide_util'):
            pairs = [(float(r['fifo_' + metric]), float(r['easy_' + metric])) for r in repeats if r['fifo_' + metric] and r['easy_' + metric]]
            diffs = [b - a for a, b in pairs]
            output.append(dict(load=keys[0], wide_share=keys[1], limit_factor=keys[2], metric=metric,
                               valid_seeds=len(pairs), fifo=mean(a for a, _ in pairs) if pairs else None,
                               easy=mean(b for _, b in pairs) if pairs else None, delta=mean(diffs) if diffs else None,
                               delta_min=min(diffs, default=None), delta_max=max(diffs, default=None)))
    write_csv(directory / 'summary.csv', output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    summarize(parser.parse_args().directory)
