"""Independent, preregistered four-cohort probe. Run from the project root."""
import cmath
import csv
import math
import random
import statistics
from pathlib import Path


def distance(x, t):
    return abs((x - t + 180) % 360 - 180)


def main():
    rows = []
    for seed in range(100):
        rng = random.Random(seed)
        eps = [rng.gauss(0, 5) for _ in range(60)]
        for label, zeroes, target in [('seam', 60, 0), ('interior', 0, 180), ('balanced', 30, None), ('imbalanced', 42, 0)]:
            angles = [(v + (0 if i < zeroes else 180)) % 360 for i, v in enumerate(eps)]
            z = sum(cmath.rect(1, math.radians(a)) for a in angles) / len(angles)
            circular = math.degrees(cmath.phase(z)) % 360
            arithmetic = statistics.mean(angles)
            gain = None if target is None else distance(arithmetic, target) - distance(circular, target)
            rows.append((seed, label, arithmetic, circular, abs(z), abs(z) >= .25, gain))
    with Path(__file__).with_name('v0_trials.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['seed', 'cohort', 'arithmetic_deg', 'circular_deg', 'R', 'reported', 'paired_gain_deg'])
        writer.writerows(rows)
    for label in ('seam', 'interior', 'balanced', 'imbalanced'):
        group = [r for r in rows if r[1] == label]
        gains = [r[-1] for r in group if r[-1] is not None]
        print(label, 'reported', sum(r[5] for r in group), '/', len(group), 'median paired gain (deg)', statistics.median(gains) if gains else 'undefined')


if __name__ == '__main__':
    main()
