"""Census of all ordered two-district margins for 1 <= N_i <= 6."""
import argparse
import csv
import gzip
import io
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from margin_witness import District, analyze, merge


def possible(n):
    grouped = defaultdict(list)
    for ay in range(n + 1):
        for an in range(n + 1 - ay):
            for by in range(n + 1 - ay - an):
                bn = n - ay - an - by
                grouped[(ay + an, ay + by)].append((ay, an, by, bn))
    return grouped


def implied(cells, a, b):
    return {Fraction(t[0], a) - Fraction(t[2], b) for t in cells}


def check_case(districts, raw, pooled_raw, records):
    fine = analyze(districts)
    coarse_districts = merge(districts, {d.name: 'all' for d in districts})
    coarse = analyze(coarse_districts)
    a, b = fine['totals']['A'], fine['totals']['B']
    counts = Counter(cases=1, fine_tables=len(raw))
    for report, catalog, rows in [(fine, raw, districts), (coarse, pooled_raw, coarse_districts)]:
        endpoints = []
        for side in ('lower_witness', 'upper_witness'):
            w = report[side]
            assert len(w) == len(rows)
            aggregate = [0] * 4
            for d, row in zip(rows, w):
                k = tuple(row[key] for key in ('A_yes','A_no','B_yes','B_no'))
                assert row['district'] == d.name and min(k) >= 0
                assert sum(k) == d.n and sum(k[:2]) == d.a and k[0] + k[2] == d.y
                aggregate = [x + y for x, y in zip(aggregate, k)]
            assert tuple(aggregate) in catalog
            endpoints.append(tuple(aggregate))
        c = report['contrast']
        if not a or not b:
            assert not c['defined']
            continue
        actual = implied(catalog, a, b)
        predicted = {c['lower'] + j*c['step'] for j in range(c['count'])}
        assert c['defined'] and actual == predicted
        assert implied([endpoints[0]], a, b) == {min(actual)}
        assert implied([endpoints[1]], a, b) == {max(actual)}
        assert set(c['signs']) == {('negative' if z<0 else 'positive' if z>0 else 'zero') for z in actual}
    if records:
        row = [value for d in districts for value in (d.n, d.a, d.y)]
        for report in (fine, coarse):
            contrast = report['contrast']
            row.extend([*report['A_yes_range'], contrast.get('lower'), contrast.get('upper'),
                        ','.join(contrast.get('signs', []))])
        records.writerow([*row, len(raw), len(pooled_raw), fine['regression']['slope']])
    if not a or not b:
        counts['undefined_contrast'] = 1
        return counts
    fine_set = implied(raw, a, b)
    coarse_set = implied(pooled_raw, a, b)
    assert fine_set <= coarse_set
    counts['strict_expansion'] = int(fine_set < coarse_set)
    counts['unique_sign_lost'] = int(len(fine['contrast']['signs']) == 1 and len(coarse['contrast']['signs']) > 1)
    counts['crosses_without_zero'] = int(min(fine_set) < 0 < max(fine_set) and 0 not in fine_set)
    slope = fine['regression']['slope']
    p, q = districts
    dx = Fraction(q.a, q.n) - Fraction(p.a, p.n)
    oracle_slope = (Fraction(q.y, q.n) - Fraction(p.y, p.n))/dx if dx else None
    assert slope == oracle_slope
    if slope is None:
        counts['undefined_OLS'] = 1
    else:
        counts['OLS_outside_bounds'] = int(slope < min(fine_set) or slope > max(fine_set))
        counts['positive_OLS_negative_feasible'] = int(slope > 0 and min(fine_set) < 0)
    return counts


def run(records=None, size=6):
    catalogs = {n: possible(n) for n in range(1, 2*size+1)}
    columns = ['N1','N2','cases','fine_tables','undefined_contrast','strict_expansion',
               'unique_sign_lost','crosses_without_zero','undefined_OLS',
               'OLS_outside_bounds','positive_OLS_negative_feasible']
    writer = csv.DictWriter(sys.stdout, columns, restval=0, lineterminator='\n')
    writer.writeheader()
    for n1, n2 in product(range(1, size+1), repeat=2):
        counts = Counter()
        for ((a1,y1), t1), ((a2,y2),t2) in product(catalogs[n1].items(), catalogs[n2].items()):
            districts = [District('a',n1,a1,y1), District('b',n2,a2,y2)]
            raw = [tuple(map(sum, zip(u,v))) for u,v in product(t1,t2)]
            pooled = catalogs[n1+n2][a1+a2,y1+y2]
            counts.update(check_case(districts, raw, pooled, records))
        writer.writerow(dict(N1=n1, N2=n2, **counts))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--records', type=Path, help='save one record per ordered margin pair (.csv.gz)')
    args = parser.parse_args()
    if args.records:
        with args.records.open('wb') as raw, gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as zipped:
            with io.TextIOWrapper(zipped, encoding='utf-8', newline='') as stream:
                records = csv.writer(stream, lineterminator='\n')
                fields = ['N1','A1','Y1','N2','A2','Y2']
                for level in ('fine', 'pool'):
                    fields.extend(level + '_' + key for key in ('min_x','max_x','min_gap','max_gap','signs'))
                records.writerow(fields + ['fine_tables','pool_tables','fine_OLS'])
                run(records)
    else:
        run()
