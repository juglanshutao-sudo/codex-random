"""Reproduce the exhaustive four-person study and the seeded size controls."""
import argparse
import csv
import json
import random
from collections import Counter
from math import prod
from pathlib import Path

import oracle4
import repair


def as_profile(rows):
    return {str(i): [str(j) for j in row] for i, row in enumerate(rows)}


def as_fixed(mates):
    return [[str(i), str(j)] for i, j in enumerate(mates) if i < j]


def checked_run(profile, fixed=None):
    cert = repair.solve(profile, fixed)
    repair.verify(profile, cert, fixed)
    # An independent stability check uses sequential list scans on the output.
    mates = [0] * len(profile)
    for u, v in cert['matching']:
        mates[int(u)], mates[int(v)] = int(v), int(u)
    rows = [list(map(int, cert['repaired_preferences'][str(i)])) for i in range(len(profile))]
    if not oracle4.stable(rows, mates):
        raise RuntimeError(('unstable witness', cert))
    return cert


def all_four(directory):
    any_cost = oracle4.distances(oracle4.MATES)
    fixed_cost = [oracle4.distances([m]) for m in oracle4.MATES]
    any_hist, fixed_hist = Counter(), Counter()
    with (directory / 'four.csv').open('w', newline='') as stream:
        raw = csv.writer(stream)
        raw.writerow(['row0', 'row1', 'row2', 'row3', 'any_oracle', 'any_solver',
                      'fixed0_oracle', 'fixed0_solver', 'fixed1_oracle', 'fixed1_solver',
                      'fixed2_oracle', 'fixed2_solver'])
        for state in oracle4.STATES:
            profile = as_profile(oracle4.unpack(state))
            got = checked_run(profile)['cost']
            row = [*state, any_cost[state], got]
            if got != any_cost[state]:
                raise RuntimeError(('global mismatch', state, got, any_cost[state]))
            any_hist[got] += 1
            for mates, answers in zip(oracle4.MATES, fixed_cost):
                fixed = checked_run(profile, as_fixed(mates))['cost']
                if fixed != answers[state]:
                    raise RuntimeError(('fixed mismatch', state, mates, fixed, answers[state]))
                fixed_hist[fixed] += 1
                row.extend([answers[state], fixed])
            raw.writerow(row)
    return dict(global_cost_histogram=dict(sorted(any_hist.items())),
                fixed_cost_histogram=dict(sorted(fixed_hist.items())),
                comparisons=sum(any_hist.values())+sum(fixed_hist.values()),
                mismatches=0)


def zero_baseline(rows):
    """Enumerate pairings by choosing the highest unpaired index, count raw blockers."""
    mates = [None]*len(rows)
    stable_count, minimum, total = 0, float('inf'), 0

    def visit():
        nonlocal stable_count, minimum, total
        unpaired = [i for i, mate in enumerate(mates) if mate is None]
        if not unpaired:
            total += 1
            desires = [set(row[:row.index(mates[i])]) for i, row in enumerate(rows)]
            count = sum(1 for i, wants in enumerate(desires)
                        for j in wants if i < j and i in desires[j])
            stable_count += count == 0
            minimum = min(minimum, count)
            return
        i = unpaired.pop()
        for j in unpaired:
            mates[i], mates[j] = j, i
            visit()
            mates[i] = mates[j] = None
    visit()
    if total != prod(range(1, len(rows), 2)):
        raise RuntimeError('baseline missed a perfect matching')
    return stable_count, minimum


def sample(n, seed, condition):
    rng = random.Random(seed)
    rows = [rng.sample([j for j in range(n) if j != i], n-1) for i in range(n)]
    if condition == 'mutual_01':
        for i, mate in ((0, 1), (1, 0)):
            rows[i].remove(mate)
            rows[i].insert(0, mate)
    return rows


def size_study(directory):
    summary = {}
    with (directory / 'sizes.csv').open('w', newline='') as stream:
        fields = ['n', 'condition', 'seed', 'mutual_first_pairs', 'stable_count', 'min_initial_blockers',
                  'cost', 'chosen_initial_blockers', 'matchings_examined', 'branch_calls', 'cost_prunes']
        raw = csv.DictWriter(stream, fieldnames=fields)
        raw.writeheader()
        for n, trials in ((6, 64), (8, 64), (10, 16)):
            for condition in ('uniform', 'mutual_01'):
                histogram = Counter()
                max_nodes = 0
                for seed in range(trials):
                    rows = sample(n, seed, condition)
                    stable_count, min_blocks = zero_baseline(rows)
                    cert = checked_run(as_profile(rows))
                    if (cert['cost'] == 0) != (stable_count > 0):
                        raise RuntimeError(('zero baseline mismatch', n, seed, condition))
                    raw.writerow(dict(n=n, condition=condition, seed=seed,
                                      mutual_first_pairs=sum(i < r[0] and rows[r[0]][0] == i
                                                             for i, r in enumerate(rows)),
                                      stable_count=stable_count, min_initial_blockers=min_blocks,
                                      cost=cert['cost'], chosen_initial_blockers=len(cert['blockers_before']),
                                      **cert['search']))
                    histogram[cert['cost']] += 1
                    max_nodes = max(max_nodes, cert['search']['branch_calls'])
                summary[f'{n}/{condition}'] = dict(cost_histogram=dict(sorted(histogram.items())),
                                                   maximum_branch_calls=max_nodes)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='output directory for CSV and JSON')
    directory = parser.parse_args().out
    directory.mkdir(parents=True, exist_ok=True)
    result = dict(four=all_four(directory), larger=size_study(directory))
    rendered = json.dumps(result, indent=2)
    (directory / 'summary.json').write_text(rendered+'\n', encoding='utf-8')
    print(rendered)


if __name__ == '__main__':
    main()
