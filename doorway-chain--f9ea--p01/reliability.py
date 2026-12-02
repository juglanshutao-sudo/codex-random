"""Measure individual time-average error from the registered trial archive."""
import argparse
from collections import defaultdict
import csv
import itertools
import math
from pathlib import Path
import statistics
import sys
from doorway import GRAPHS, METHODS, REPLICATES, TIMES, Rows


def individual_errors(rows):
    groups = defaultdict(dict)
    for row in rows:
        key = (row['graph'], int(row['m']), int(row['r']), row['method'], int(row['t']))
        seed = int(row['seed'])
        visits, crossings = int(row['right_visits']), int(row['crossings'])
        if seed in groups[key] or not (0 <= visits <= key[-1] and 0 <= crossings <= key[-1]):
            raise ValueError(f"duplicate trajectory or invalid counts at {key}, seed {seed}")
        groups[key][seed] = (visits, crossings)
    keys = list(itertools.product(GRAPHS, (6, 12, 24), (1, 4), METHODS, TIMES))
    if set(groups) != set(keys):
        raise ValueError("archive must cover all registered conditions")
    output = []
    for key in keys:
        graph, m, r, method, t = key
        if set(groups[key]) != set(range(REPLICATES)):
            raise ValueError(f"archive does not contain every registered seed for {key}")
        target = r/(1+r)
        values = [visits/t for visits, _ in groups[key].values()]
        errors = [v-target for v in values]
        output.append(dict(graph=graph, m=m, r=r, method=method, t=t, chains=len(values),
                           target=target, mean_bias=statistics.mean(errors),
                           mean_abs_error=statistics.mean(map(abs, errors)),
                           rms_error=math.sqrt(statistics.mean(e*e for e in errors)),
                           sample_sd=statistics.stdev(values),
                           median_occupancy=statistics.median(values),
                           errors_over_quarter=sum(abs(e)>0.25 for e in errors),
                           zero_crossings=sum(c==0 for _, c in groups[key].values())))
    return output


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("chains", type=Path)
    args = p.parse_args()
    try:
        with args.chains.open(newline="") as stream:
            rows = individual_errors(csv.DictReader(stream))
        emit = Rows(sys.stdout)
        for row in rows:
            emit(row)
    except (OSError, ValueError, KeyError) as exc:
        p.exit(2, f"Cannot analyze archive: {exc}\n")
