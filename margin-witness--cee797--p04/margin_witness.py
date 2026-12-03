"""Exact group-rate contrasts from district-level binary margins. Python 3.10+."""
import argparse
import csv
import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path


@dataclass(frozen=True)
class District:
    name: str
    n: int
    a: int
    y: int

    def limits(self):
        return max(0, self.a + self.y - self.n), min(self.a, self.y)

    def cells(self, x):
        return dict(district=self.name, A_yes=x, A_no=self.a - x,
                    B_yes=self.y - x, B_no=self.n - self.a - self.y + x)


def read_csv(path, columns):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        if sorted(reader.fieldnames or []) != sorted(columns):
            raise ValueError(f'{path}: expected header {",".join(columns)}')
        rows = []
        for row in reader:
            if None in row or any(v is None or not v.strip() for v in row.values()):
                raise ValueError(f'{path}:{reader.line_num}: missing or extra cell')
            rows.append({k: v.strip() for k, v in row.items()})
        if not rows:
            raise ValueError(f'{path}: no data rows')
        return rows


def keyed(rows, path):
    by_name = {}
    for row in rows:
        name = row['district']
        if name in by_name:
            raise ValueError(f'{path}: duplicate district {name!r}')
        by_name[name] = row
    return by_name


def load_margins(path):
    rows = keyed(read_csv(path, ['district', 'N', 'A', 'Y']), path)
    result = []
    for name, row in rows.items():
        try:
            n, a, y = (int(row[k], 10) for k in ('N', 'A', 'Y'))
        except ValueError as exc:
            raise ValueError(f'{path}: {name!r}: N,A,Y require integers') from exc
        if n <= 0 or not (0 <= a <= n and 0 <= y <= n):
            raise ValueError(f'{path}: {name!r}: require N>0 and 0<=A,Y<=N')
        result.append(District(name, n, a, y))
    return result


def load_map(path, districts):
    rows = keyed(read_csv(path, ['district', 'group']), path)
    expected = {d.name for d in districts}
    if expected != rows.keys():
        raise ValueError(f'{path}: missing {sorted(expected - rows.keys())}, '
                         f'unknown {sorted(rows.keys() - expected)}')
    return {name: row['group'] for name, row in rows.items()}


def merge(districts, mapping):
    buckets = defaultdict(lambda: [0, 0, 0])
    for d in districts:
        totals = buckets[mapping[d.name]]
        totals[0] += d.n
        totals[1] += d.a
        totals[2] += d.y
    return [District(name, *v) for name, v in buckets.items()]


def regression(districts, *, population=False):
    """Exact weighted least squares with an intercept on district share pairs."""
    points = [(d.n if population else 1, Fraction(d.a, d.n), Fraction(d.y, d.n))
              for d in districts]
    total_weight = sum(w for w, _, _ in points)
    mean_x = sum(w * x for w, x, _ in points) / total_weight
    mean_y = sum(w * y for w, _, y in points) / total_weight
    variance = sum(w * (x - mean_x) ** 2 for w, x, _ in points)
    if not variance:
        return dict(slope=None, intercept=None, reason='constant_A_share')
    slope = sum(w * (x - mean_x) * (y - mean_y) for w, x, y in points) / variance
    return dict(slope=slope, intercept=mean_y - slope * mean_x)


def contrast(n, a, y, lo, hi):
    b = n - a
    if not a or not b:
        return dict(defined=False, reason='empty_A' if not a else 'empty_B')
    step = Fraction(n, a * b)
    offset = Fraction(y, b)
    lower, upper = step * lo - offset, step * hi - offset
    zero_x = Fraction(a * y, n)
    signs = []
    if lower < 0:
        signs.append('negative')
    if zero_x.denominator == 1 and lo <= zero_x <= hi:
        signs.append('zero')
    if upper > 0:
        signs.append('positive')
    return dict(defined=True, lower=lower, upper=upper, width=upper-lower,
                step=step, count=hi-lo+1, signs=signs)


def target_witness(districts, c, target):
    """Construct one table for a reachable contrast, or give its adjacent values."""
    result = dict(value=target, attainable=False)
    if not c['defined']:
        return dict(result, reason=c['reason'])
    index = (target - c['lower']) / c['step']
    if index.denominator != 1 or not 0 <= index < c['count']:
        floor = index.numerator // index.denominator
        ceil = -(-index.numerator // index.denominator)
        prev = min(floor, c['count'] - 1)
        following = max(0, ceil)
        result.update(reason='outside_bounds' if target < c['lower'] or target > c['upper'] else 'off_lattice',
                      at_or_below=c['lower'] + prev*c['step'] if prev >= 0 else None,
                      at_or_above=c['lower'] + following*c['step'] if following < c['count'] else None)
        return result
    needed = int(index)
    witness = []
    for d in districts:
        lo, hi = d.limits()
        extra = min(needed, hi - lo)
        witness.append(d.cells(lo + extra))
        needed -= extra
    return dict(value=target, attainable=True, witness=witness)


def analyze(districts, *, weights=False, target=None):
    n, a, y = map(sum, zip(*[(d.n, d.a, d.y) for d in districts]))
    lows, highs = zip(*(d.limits() for d in districts))
    lo, hi = sum(lows), sum(highs)
    c = contrast(n, a, y, lo, hi)
    fit = regression(districts)
    report = dict(totals=dict(N=n, A=a, B=n-a, Y=y), regression=fit,
                  A_yes_range=[lo, hi], lower_witness=[d.cells(x) for d, x in zip(districts, lows)],
                  upper_witness=[d.cells(x) for d, x in zip(districts, highs)], contrast=c)
    fits = [fit]
    if weights:
        population_fit = regression(districts, population=True)
        report['population_regression'] = population_fit
        fits.append(population_fit)
    for model in fits:
        if model['slope'] is not None and c['defined']:
            index = (model['slope'] - c['lower']) / c['step']
            model['inside_bounds'] = c['lower'] <= model['slope'] <= c['upper']
            model['attainable'] = model['inside_bounds'] and index.denominator == 1
    if target is not None:
        report['target'] = target_witness(districts, c, target)
    return report


def compare(districts, mapping, **options):
    released = merge(districts, mapping)
    before, after = analyze(districts, **options), analyze(released, **options)
    delta = None
    if before['contrast']['defined']:
        delta = after['contrast']['width'] - before['contrast']['width']
    return dict(fine=before, released=after, grouping=mapping, width_increase=delta)


def partitions(n, k):
    """Canonical restricted-growth labels for every partition into exactly k blocks."""
    if k == 1:
        yield (0,) * n
        return
    pending = [((0,), 1)]
    while pending:
        labels, used = pending.pop()
        remaining = n - len(labels)
        if remaining == k - used:
            yield labels + tuple(range(used, k))
            continue
        for label in reversed(range(min(used + 1, k))):
            pending.append((labels + (label,), max(used, label + 1)))


def plan(districts, k, **options):
    if not 1 <= k <= len(districts):
        raise ValueError(f'number of published groups must lie in [1, {len(districts)}]')
    districts = sorted(districts, key=lambda d: d.name)
    fine = analyze(districts, **options)
    output = dict(published_groups=k, fine=fine)
    if not fine['contrast']['defined']:
        return dict(output, reason=fine['contrast']['reason'])
    totals = fine['totals']
    best = {}
    distribution = defaultdict(int)
    scanned = 0
    for labels in partitions(len(districts), k):
        groups = {d.name: label for d, label in zip(districts, labels)}
        lo, hi = map(sum, zip(*(g.limits() for g in merge(districts, groups))))
        c = contrast(totals['N'], totals['A'], totals['Y'], lo, hi)
        signs = tuple(c['signs'])
        distribution[signs] += 1
        scanned += 1
        objectives = ['narrowest']
        if list(signs) == fine['contrast']['signs']:
            objectives.append('narrowest_preserving_signs')
        for objective in objectives:
            previous = best.get(objective)
            if previous is None or hi - lo < previous['span']:
                best[objective] = dict(span=hi-lo, ties=1, labels=labels)
            elif hi - lo == previous['span']:
                previous['ties'] += 1
    choices = {}
    for objective in ('narrowest', 'narrowest_preserving_signs'):
        winner = best.get(objective)
        if winner is None:
            choices[objective] = None
            continue
        mapping = {d.name: f"G{label+1}" for d,label in zip(districts, winner['labels'])}
        released = analyze(merge(districts, mapping), **options)
        choices[objective] = dict(grouping=mapping, optimal_partitions=winner['ties'],
                                  added_values=released['contrast']['count']-fine['contrast']['count'],
                                  width_increase=released['contrast']['width']-fine['contrast']['width'],
                                  released=released)
    return dict(output, scanned_partitions=scanned,
                sign_counts=[dict(signs=list(key), partitions=v) for key,v in sorted(distribution.items())],
                choices=choices)


def describe_plan(report):
    k = report['published_groups']
    if 'reason' in report:
        return f"Cannot rank {k}-group partitions: {report['reason']}"
    lines = [f"Scanned {report['scanned_partitions']} partitions into {k} published groups."]
    for row in report['sign_counts']:
        lines.append(f"  {', '.join(row['signs'])}: {row['partitions']} partitions")
    lines.append(describe(report, sections=('fine',)))
    for objective, proposal in report['choices'].items():
        if proposal is None:
            lines.append(f"[{objective}] no feasible partition")
            continue
        mapping = proposal['grouping']
        lines.append(f"[{objective}] {proposal['optimal_partitions']} tied optimal solution(s); " +
                     ', '.join(f"{d} -> {g}" for d,g in mapping.items()))
        lines.append(describe(proposal, sections=('released',)))
    return '\n'.join(lines)


def describe(report, *, sections=('fine', 'released')):
    lines = []
    for key in sections:
        section = report[key]
        totals = section['totals']
        lines.append(f"[{key}] N={totals['N']} A={totals['A']} B={totals['B']} Y={totals['Y']}")
        c = section['contrast']
        if c['defined']:
            lines.append(f"  rate(A) - rate(B) in [{c['lower']}, {c['upper']}]; "
                         f"{c['count']} attainable value(s), step {c['step']}, signs {', '.join(c['signs'])}")
        else:
            lines.append(f"  contrast undefined ({c['reason']})")
        for model, label in [('regression', 'Equal-district OLS'), ('population_regression', 'Population WLS')]:
            if model not in section:
                continue
            fit = section[model]
            if fit['slope'] is None:
                lines.append(f"  {label} slope undefined ({fit['reason']})")
            else:
                lines.append(f"  {label} slope {fit['slope']}, intercept {fit['intercept']}, "
                             f"inside bounds {fit['inside_bounds']}, on lattice {fit['attainable']}")
        if 'target' in section:
            query = section['target']
            lines.append(f"  target {query['value']}: " +
                         ('attainable' if query['attainable'] else query['reason']))
            if 'at_or_below' in query:
                lines.append(f"    adjacent feasible differences: {query['at_or_below']}, {query['at_or_above']}")
            if query['attainable']:
                lines.append('    district | A_yes | A_no | B_yes | B_no')
                lines.extend('    ' + ' | '.join(map(str, row.values())) for row in query['witness'])
        for end in ('lower', 'upper'):
            lines.append(f'  {end} witness: district | A_yes | A_no | B_yes | B_no')
            for row in section[f'{end}_witness']:
                lines.append('    ' + ' | '.join(map(str, row.values())))
    if 'width_increase' in report:
        delta = report['width_increase']
        lines.append(f"Width increase: {delta if delta is not None else 'undefined'}")
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('margins', help='CSV with district,N,A,Y')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--merge', metavar='CSV', help='district,group CSV. Default pools all districts.')
    mode.add_argument('--plan', type=int, metavar='K',
                      help='scan all partitions into K nonempty published groups (combinatorial cost)')
    parser.add_argument('--weights', action='store_true', help='also fit population-weighted district regression')
    parser.add_argument('--target', metavar='GAP', help='exact fraction or decimal group-rate difference to certify')
    parser.add_argument('--json', action='store_true', help='machine-readable exact rational strings')
    args = parser.parse_args(argv)
    try:
        districts = load_margins(args.margins)
        target = None if args.target is None else Fraction(args.target)
        if args.plan is not None:
            report = plan(districts, args.plan, weights=args.weights, target=target)
            describe_output = describe_plan
        else:
            mapping = (load_map(args.merge, districts) if args.merge
                       else {d.name: 'ALL' for d in districts})
            report = compare(districts, mapping, weights=args.weights, target=target)
            describe_output = describe
    except (OSError, ValueError, ZeroDivisionError, csv.Error) as exc:
        parser.exit(2, f'input error: {exc}\n')
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str)
          if args.json else describe_output(report))


if __name__ == '__main__':
    main()
