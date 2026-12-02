"""Fixed-algorithm sensitivity audit. Defaults are for comparison, not tuning."""
import argparse
import csv
import math
import sys
from pathlib import Path
from statistics import median

from mileage import SOURCE, served_counts, train
from model import conformal_radius

SEEDS = (552, 553, 554, 555, 556)
LEVELS = (.80, .90, .95)


def compare(bundle, levels):
    scores = [r['abs_error'] for r in bundle['calibration']]
    for level in levels:
        radius, rank = conformal_radius(scores, level)
        for partition in ('historical', 'future'):
            held = [r for r in bundle['held_out'] if r['partition'] == partition]
            # Positive residual means the model underestimated efficiency.
            residuals = [r['observed_mpg'] - r['point_mpg'] for r in held]
            low = sum(r['observed_mpg'] < r['point_mpg'] - radius for r in held)
            high = sum(r['observed_mpg'] > r['point_mpg'] + radius for r in held)
            flags = [r['point_mpg'] - radius <= r['observed_mpg'] <= r['point_mpg'] + radius for r in held]
            hits = sum(flags)
            policy = served_counts(held, flags)
            yield dict(seed=bundle['seed'], nominal=level, partition=partition, rank=rank,
                       radius_mpg=round(radius, 6), n=len(held), hits=hits,
                       coverage=round(hits / len(held), 6), below=low, above=high,
                       median_observed_minus_predicted_mpg=round(median(residuals), 6), **policy)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data', type=Path, default=SOURCE)
    p.add_argument('--seeds', type=int, nargs='+', default=SEEDS)
    p.add_argument('--levels', type=float, nargs='+', default=LEVELS)
    args = p.parse_args()
    try:
        if not all(math.isfinite(q) and 0 < q < 1 for q in args.levels):
            raise ValueError('coverage levels must be finite and strictly between 0 and 1')
        # Train once per seed, then reuse exactly those scores at every level.
        rows = [row for seed in args.seeds
                for row in compare(train(args.data, seed, args.levels[0]), args.levels)]
        out = csv.DictWriter(sys.stdout, list(rows[0]), lineterminator='\n')
        out.writeheader()
        out.writerows(rows)
    except (OSError, ValueError) as exc:
        p.exit(2, f'sensitivity: {exc}\n')


if __name__ == '__main__':
    main()
