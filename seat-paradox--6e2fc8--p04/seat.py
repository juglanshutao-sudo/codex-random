#!/usr/bin/env python3
"""Seat Paradox Atlas • exact apportionment on primitive population grids."""
import argparse
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from contextlib import nullcontext
from fractions import Fraction
from itertools import combinations, product, tee


def pairwise(values):
    left, right = tee(values)
    next(right, None)
    return zip(left, right)


def populations(total, groups, minimum=1):
    """Nondecreasing positive partitions of an exact total, including repeats."""
    if groups == 1:
        if total >= minimum:
            yield (total,)
        return
    for first in range(minimum, total // groups + 1):
        for tail in populations(total - first, groups - 1, first):
            yield (first,) + tail


def quotas(population, house):
    total = sum(population)
    return tuple(divmod(house * p, total) for p in population)


def hamilton(population, house):
    """Every legal outcome. First outcome breaks cutoff ties by lower index."""
    parts = quotas(population, house)
    base = [whole for whole, _ in parts]
    extra = house - sum(base)
    if not extra:
        return (tuple(base),)
    remainders = [r for _, r in parts]
    cutoff = sorted(remainders, reverse=True)[extra - 1]
    tied = [i for i, r in enumerate(remainders) if r == cutoff]
    for i, r in enumerate(remainders):
        base[i] += int(r > cutoff)
    outcomes = []
    for winners in combinations(tied, house - sum(base)):
        seats = base.copy()
        for i in winners:
            seats[i] += 1
        outcomes.append(tuple(seats))
    return tuple(outcomes)


def divisor_path(population, last_house, method):
    """Increment the highest p/d. Equal quotients retain the first group."""
    step = 1 if method == 'jefferson' else 2
    seats = [0] * len(population)
    denominators = [1] * len(population)
    yield tuple(seats)
    for _ in range(last_house):
        best = 0
        for i in range(1, len(population)):
            if population[i] * denominators[best] > population[best] * denominators[i]:
                best = i
        seats[best] += 1
        denominators[best] += step
        yield tuple(seats)


def loses(before, after):
    return any(y < x for x, y in zip(before, after))


def certificate(population, house):
    endpoints = []
    for h in (house, house + 1):
        parts = quotas(population, h)
        endpoints.append(dict(house=h, floor=[q for q, _ in parts],
                              remainder=[r for _, r in parts], denominator=sum(population),
                              hamilton=hamilton(population, h)))
    changes = []
    for left, right in product(*(x['hamilton'] for x in endpoints)):
        changes.append(dict(before=left, after=right,
                            losers_zero_based=[i for i in range(len(left)) if left[i] > right[i]]))
    baseline = {}
    for method in ('jefferson', 'webster'):
        path = list(divisor_path(population, house + 1, method))
        baseline[method] = path[-2:]
    return dict(population=population, endpoints=endpoints, transitions=changes,
                baseline_fixed_index=baseline)


def skew(population):
    if population[-1] <= 2 * population[0]:
        return 'low'
    if population[-1] >= 4 * population[0]:
        return 'high'
    return 'middle'


FIELDS = ('pairs', 'eligible', 'excluded', 'hamilton_losses', 'jefferson_losses',
          'webster_losses', 'fixed_index_losses_all', 'certain_losses_all', 'possible_losses_all')


def measure(left, right, j_pair, w_pair):
    outcomes = [loses(a, b) for a, b in product(left, right)]
    eligible = len(outcomes) == 1
    return dict(zip(FIELDS, (1, int(eligible), int(not eligible),
                             int(eligible and outcomes[0]),
                             int(eligible and loses(*j_pair)), int(eligible and loses(*w_pair)),
                             int(outcomes[0]), int(all(outcomes)), int(any(outcomes)))))


def rate(numerator, denominator):
    return str(Fraction(numerator, denominator)) if denominator else None


def describe(count):
    result = {name: count[name] for name in FIELDS}
    result['eligible_rate'] = rate(count['hamilton_losses'], count['eligible'])
    result['tie_envelope_all'] = [rate(count[x], count['pairs']) for x in
                                  ('certain_losses_all', 'possible_losses_all')]
    return result


def study(groups, max_total, first, last, rows=None):
    totals = defaultdict(Counter)
    by_k = defaultdict(Counter)
    vectors = Counter()
    min_key = None
    fields = ('population', 'house', 'band') + FIELDS
    writer = csv.DictWriter(rows, fieldnames=fields) if rows else None
    if writer:
        writer.writeheader()
    for k in groups:
        for total in range(k, max_total + 1):
            for p in populations(total, k):
                if math.gcd(*p) != 1:
                    continue
                band = skew(p)
                vectors[k] += 1
                ham = (hamilton(p, h) for h in range(first, last + 2))
                divisors = []
                for method in ('jefferson', 'webster'):
                    path = list(divisor_path(p, last + 1, method))
                    divisors.append(pairwise(path[first:]))
                for h, ((a, b), j_pair, w_pair) in enumerate(zip(pairwise(ham), *divisors), first):
                    row = measure(a, b, j_pair, w_pair)
                    totals[band].update(row)
                    by_k[k, band].update(row)
                    if writer:
                        writer.writerow(dict(population=' '.join(map(str, p)), house=h, band=band, **row))
                    key = (total, k, h, p)
                    if row['hamilton_losses'] and (min_key is None or key < min_key):
                        min_key = key
    lo, hi = (totals[band] for band in ('low', 'high'))
    difference = None
    if lo['eligible'] and hi['eligible']:
        difference = str(Fraction(hi['hamilton_losses'], hi['eligible'])
                         - Fraction(lo['hamilton_losses'], lo['eligible']))
    bands = ('low', 'middle', 'high')
    return dict(grid=dict(groups=groups, max_total=max_total, first_house=first, last_house=last,
                          primitive_vectors={str(k): vectors[k] for k in groups}),
                bands={b: describe(totals[b]) for b in bands},
                by_groups={str(k): {b: describe(by_k[k, b]) for b in bands} for k in groups},
                high_minus_low=difference,
                minimum=(certificate(min_key[3], min_key[2]) if min_key else None))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    show = sub.add_parser('show', help='Inspect both endpoints of a house expansion')
    show.add_argument('house', type=int, help='Starting house size')
    show.add_argument('population', nargs='+', type=int, help='Positive group counts in identity order')
    grid = sub.add_parser('study', help='Compute exact exhaustive band counts (JSON)')
    grid.add_argument('--groups', nargs='+', type=int, default=[3, 4])
    grid.add_argument('--max-total', type=int, default=32)
    grid.add_argument('--first-house', type=int, default=1)
    grid.add_argument('--last-house', type=int, default=30)
    grid.add_argument('--rows', help='Write one CSV row per tested vector and starting house')
    args = parser.parse_args()
    if args.command == 'show':
        if args.house < 1 or min(args.population) < 1:
            parser.error('House size and all populations must be positive.')
        result = certificate(args.population, args.house)
    else:
        groups = sorted(set(args.groups))
        if min(groups) < 2 or args.max_total < max(groups):
            parser.error('Use at least two groups and a total covering every requested group count.')
        if not 1 <= args.first_house <= args.last_house:
            parser.error('Starting houses must satisfy 1 <= first <= last.')
        try:
            with (open(args.rows, 'w', newline='', encoding='utf-8') if args.rows else nullcontext()) as rows:
                result = study(groups, args.max_total, args.first_house, args.last_house, rows)
        except OSError as exc:
            parser.exit(2, f'Cannot write row export: {exc}\n')
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    print()


if __name__ == '__main__':
    main()
