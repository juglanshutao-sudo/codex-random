"""Recreate calibration, held-out trials and paired bootstrap intervals."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
import random
from statistics import mean

from sunadmit import WEATHERS, make_trace, simulate


def write_rows(path, rows):
    with path.open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def loss(stats):
    return stats['off_minutes'] / stats['slots'] + 1 - stats['served'] / stats['requests']


def bootstrap(values):
    rng = random.Random(73291)
    means = sorted(mean(rng.choices(values, k=len(values))) for _ in range(1500))
    return tuple(round(x, 5) for x in (mean(values), means[37], means[1462]))


def run(out):
    out.mkdir(exist_ok=True, parents=True)
    calibration = []
    selected = {}
    runs = []
    pairs = defaultdict(lambda: defaultdict(list))
    for capacity in [1800, 3600, 7200]:
        training = [make_trace('flicker', seed) for seed in range(8)]
        scores = []
        for point in range(11):
            fraction = point / 10
            score = mean(loss(simulate(t,'fixed',capacity,fraction)) for t in training)
            calibration.append(dict(capacity=capacity,fraction=fraction,loss=round(score,8)))
            scores.append((score, fraction))
        selected[capacity] = min(scores)[1]
        for weather in WEATHERS:
            for seed in range(100,124):
                trace = make_trace(weather, seed)
                outcomes = {}
                for policy in ('greedy', 'fixed', 'budget'):
                    stats = simulate(trace, policy, capacity, selected[capacity])
                    runs.append(dict(weather=weather,seed=seed,capacity=capacity,policy=policy,
                                     fixed_fraction=selected[capacity],**stats))
                    outcomes[policy] = stats
                for baseline in ('greedy','fixed'):
                    test, ref = outcomes['budget'], outcomes[baseline]
                    bucket = pairs[weather,capacity,baseline]
                    bucket['off_minutes'].append(test['off_minutes'] - ref['off_minutes'])
                    bucket['service_pp'].append(100*(test['served']-ref['served']) / test['requests'])
    write_rows(out / 'calibration.csv', calibration)
    write_rows(out / 'runs.csv', runs)
    summary = []
    for (weather, capacity, baseline), metrics in pairs.items():
        for metric, values in metrics.items():
            estimate, lo, hi = bootstrap(values)
            summary.append(dict(weather=weather,capacity=capacity,baseline=baseline,metric=metric,
                                mean=estimate,lower=lo,upper=hi,wins=sum(
                                    (v < 0 if metric == 'off_minutes' else v > 0) for v in values)))
    write_rows(out / 'paired.csv', summary)
    print('Wrote',len(runs),'policy runs. Fixed fractions:',selected)
    for row in summary:
        if row['capacity']==3600 and row['weather']=='flicker':
            print(row)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path('evidence'))
    run(parser.parse_args().out)
