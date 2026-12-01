"""Reproduce all tabular exhibits from generated ballots. No downloads or dependencies."""
import argparse
import csv
import json
import math
import random
from pathlib import Path
from statistics import NormalDist

from circuit import RANKINGS, census, classify, counts_from_bars, profiles


def simulate(n, culture, seed, trials):
    rng = random.Random(seed)
    hits = 0
    for _ in range(trials):
        if culture == 'IAC':
            counts = counts_from_bars(n, sorted(rng.sample(range(n + 5), 5)))
        else:
            counts = [0] * 6
            for _ in range(n):
                counts[rng.randrange(6)] += 1
        hits += classify(counts)[0] == 'cycle'
    # Wilson score interval for independent Bernoulli cycle indicators.
    p = hits / trials
    z = NormalDist().inv_cdf(0.975)
    scale = 1 + z*z / trials
    center = (p + z*z / (2*trials)) / scale
    half = z * math.sqrt((p*(1-p) + z*z / (4*trials)) / trials) / scale
    return dict(n=n, culture=culture, seed=seed, trials=trials, hits=hits,
                probability=p, wilson_low=center-half, wilson_high=center+half)


def write_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def run(destination):
    destination.mkdir(parents=True, exist_ok=True)
    exact, examples = [], {}
    for n in range(1, 16):
        rows, sample = census(n)
        exact.extend(rows)
        if sample:
            examples[n] = sample
    write_csv(destination / 'census.csv', exact)
    (destination / 'witnesses.json').write_text(json.dumps(examples, indent=2) + '\n')
    raw = []
    for counts in profiles(5):
        event, winner, edges = classify(counts)
        weight = math.factorial(5) // math.prod(math.factorial(x) for x in counts)
        raw.append({**dict(zip(RANKINGS, counts)), **dict(zip(('AB','BC','CA'),edges)),
                    'event': event, 'winner': winner, 'ic_weight': weight, 'iac_weight': 1})
    write_csv(destination / 'all_profiles_n5.csv', raw)
    write_csv(destination / 'simulation.csv', [
        simulate(n, culture, seed, 10000)
        for n in (3, 9, 15) for culture in ('IC','IAC') for seed in (7,29,101)
    ])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path('evidence'))
    run(parser.parse_args().out)
