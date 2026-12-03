"""Recompute the preregistered grid. Each case is a self-contained JSON."""
import argparse
import csv
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pairs import run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    rows = []
    for base in (2, 3, 10):
        for length in (100, 1000, 10000):
            r = run(base, 0, length, 20261202, 200)
            assert sum(map(sum, r['observed'])) == length - 1
            assert all(sum(rep['counts_row_major']) == length - 1 for rep in r['shuffles'])
            assert all(r['observed'][i-1][j-1] == 0 for i, j in r['forbidden'])
            if base == 2:
                assert [i for i, p in enumerate(r['rotation'][0], 1) if p] == [2, 3]
            if base == 10:
                assert r['observed'][0][0] == length - 1 and r['tv_rotation'] == r['tv_product'] == 0
            if base in (2, 3) and length == 10000:
                assert r['tv_rotation'] < r['tv_product']
            path = args.directory / f'a{base}-n{length}.json'
            path.write_text(json.dumps(r, separators=(',', ':')) + '\n', encoding='utf-8')
            summary = r['shuffled_tv_product']
            rows.append(dict(base=base, length=length, transition_count=length-1,
                             forbidden=len(r['forbidden']), possible_unseen=len(r['missing_possible']),
                             tv_rotation=r['tv_rotation'], tv_product=r['tv_product'],
                             shuffle_tv_product_mean=summary['mean'], shuffle_p05=summary['p05'],
                             shuffle_p95=summary['p95']))
    with (args.directory / 'summary.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print(f'{len(rows)} grid cells, {len(rows) * 200} permutations. Primary checks passed.')


if __name__ == '__main__':
    main()
