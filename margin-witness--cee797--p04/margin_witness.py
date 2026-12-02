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


def regression(districts):
    """Equal-district-weight OLS with an intercept and exact rational moments."""
    points = [(Fraction(d.a, d.n), Fraction(d.y, d.n)) for d in districts]
    mean_x, mean_y = (sum(v) / len(points) for v in zip(*points))
    variance = sum((x - mean_x) ** 2 for x, _ in points)
    if not variance:
        return dict(slope=None, intercept=None, reason='constant_A_share')
    slope = sum((x - mean_x) * (y - mean_y) for x, y in points) / variance
    return dict(slope=slope, intercept=mean_y - slope * mean_x)


def analyze(districts):
    n, a, y = map(sum, zip(*[(d.n, d.a, d.y) for d in districts]))
    b = n - a
    lows, highs = zip(*(d.limits() for d in districts))
    lo, hi = sum(lows), sum(highs)
    fit = regression(districts)
    report = dict(totals=dict(N=n, A=a, B=b, Y=y), regression=fit,
                  A_yes_range=[lo, hi], lower_witness=[d.cells(x) for d, x in zip(districts, lows)],
                  upper_witness=[d.cells(x) for d, x in zip(districts, highs)])
    if not a or not b:
        report['contrast'] = dict(defined=False, reason='empty_A' if not a else 'empty_B')
        return report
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
    report['contrast'] = dict(defined=True, lower=lower, upper=upper, width=upper-lower,
                              step=step, count=hi-lo+1, signs=signs)
    if fit['slope'] is not None:
        index = (fit['slope'] - lower) / step
        fit['inside_bounds'] = lower <= fit['slope'] <= upper
        fit['attainable'] = fit['inside_bounds'] and index.denominator == 1
    return report


def compare(districts, mapping):
    released = merge(districts, mapping)
    before, after = analyze(districts), analyze(released)
    delta = None
    if before['contrast']['defined']:
        delta = after['contrast']['width'] - before['contrast']['width']
    return dict(fine=before, released=after, grouping=mapping, width_increase=delta)


def describe(report):
    lines = []
    for key in ('fine', 'released'):
        section = report[key]
        totals = section['totals']
        lines.append(f"[{key}] N={totals['N']} A={totals['A']} B={totals['B']} Y={totals['Y']}")
        c = section['contrast']
        if c['defined']:
            lines.append(f"  rate(A) - rate(B) in [{c['lower']}, {c['upper']}]; "
                         f"{c['count']} attainable value(s), step {c['step']}, signs {', '.join(c['signs'])}")
        else:
            lines.append(f"  contrast undefined ({c['reason']})")
        fit = section['regression']
        if fit['slope'] is None:
            lines.append(f"  OLS slope undefined ({fit['reason']})")
        else:
            lines.append(f"  OLS slope {fit['slope']}, intercept {fit['intercept']}, "
                         f"inside bounds {fit['inside_bounds']}, on lattice {fit['attainable']}")
        for end in ('lower', 'upper'):
            lines.append(f'  {end} witness: district | A_yes | A_no | B_yes | B_no')
            for row in section[f'{end}_witness']:
                lines.append('    ' + ' | '.join(map(str, row.values())))
    delta = report['width_increase']
    lines.append(f"Width increase: {delta if delta is not None else 'undefined'}")
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('margins', help='CSV with district,N,A,Y')
    parser.add_argument('--merge', metavar='CSV', help='district,group CSV. Default pools all districts.')
    parser.add_argument('--json', action='store_true', help='machine-readable exact rational strings')
    args = parser.parse_args(argv)
    try:
        districts = load_margins(args.margins)
        mapping = (load_map(args.merge, districts) if args.merge
                   else {d.name: 'ALL' for d in districts})
        report = compare(districts, mapping)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f'input error: {exc}\n')
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str)
          if args.json else describe(report))


if __name__ == '__main__':
    main()
